package org.yasoralabs.yasforma;

import android.app.Activity;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageInfo;
import android.content.pm.PackageInstaller;
import android.os.Build;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.KeyStore;
import java.util.Map;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

/** HTTPS fetch, verified download and PackageInstaller hand-off. Same applicationId and signing key keep user data. */
final class UpdateInstaller {
    static final String ACTION_STATUS = "org.yasoralabs.yasforma.UPDATE_STATUS";
    static final String PERMISSION = "org.yasoralabs.yasforma.permission.UPDATE_STATUS";
    /** Session created by this app; status broadcasts for any other id are ignored. */
    static volatile int activeSession = -1;

    interface Progress {
        void onProgress(long done, long total);
    }

    private UpdateInstaller() {}

    /** One request with manual redirects: HTTPS only, and the token never leaves the first host. */
    private static HttpURLConnection open(String url, String token, String accept) throws IOException {
        String current = url;
        String auth = token == null ? null : "Bearer " + token;
        for (int hop = 0; hop < 5; hop++) {
            HttpURLConnection c = (HttpURLConnection) new URL(current).openConnection();
            c.setInstanceFollowRedirects(false);
            c.setConnectTimeout(7000);
            c.setReadTimeout(30000);
            c.setRequestProperty("User-Agent", UpdateLogic.USER_AGENT);
            c.setRequestProperty("Accept", accept);
            if (auth != null) c.setRequestProperty("Authorization", auth);
            int code = c.getResponseCode();
            if (code >= 300 && code < 400 && c.getHeaderField("Location") != null) {
                String next = new URL(new URL(current), c.getHeaderField("Location")).toString();
                if (!UpdateLogic.allowedRedirect(next)) throw new IOException("Redirect left the allowed hosts");
                if (!new URL(next).getHost().equals(new URL(current).getHost())) auth = null;
                c.disconnect();
                current = next;
                continue;
            }
            return c;
        }
        throw new IOException("Too many redirects");
    }

    static UpdateLogic.Response get(String url, String token, String accept) throws IOException {
        HttpURLConnection c = open(url, token, accept);
        try {
            int code = c.getResponseCode();
            InputStream in = code < 400 ? c.getInputStream() : c.getErrorStream();
            StringBuilder sb = new StringBuilder();
            if (in != null) {
                byte[] buf = new byte[8192];
                for (int n; (n = in.read(buf)) > 0 && sb.length() < (1 << 20); ) sb.append(new String(buf, 0, n, StandardCharsets.UTF_8));
            }
            return new UpdateLogic.Response(code, sb.toString(), c.getHeaderField("X-RateLimit-Remaining"));
        } finally {
            c.disconnect();
        }
    }

    static File download(Context ctx, String url, String token, String name, Progress progress) throws IOException {
        if (!UpdateLogic.allowedAssetUrl(url)) throw new IOException("Refusing a download outside the configured repository");
        File dir = new File(ctx.getCacheDir(), "updates");
        //noinspection ResultOfMethodCallIgnored
        dir.mkdirs();
        File out = new File(dir, new File(name).getName());
        HttpURLConnection c = open(url, token, "application/octet-stream");
        try {
            if (c.getResponseCode() != 200) throw new IOException("Download failed (HTTP " + c.getResponseCode() + ")");
            long total = c.getContentLengthLong(), done = 0;
            try (InputStream in = c.getInputStream(); OutputStream os = new FileOutputStream(out)) {
                byte[] buf = new byte[1 << 16];
                for (int n; (n = in.read(buf)) > 0; ) {
                    done += n;
                    if (done > UpdateLogic.MAX_DOWNLOAD) throw new IOException("Download is larger than the safety limit");
                    os.write(buf, 0, n);
                    if (progress != null) progress.onProgress(done, total);
                }
            }
        } catch (IOException e) {
            //noinspection ResultOfMethodCallIgnored
            out.delete();
            throw e;
        } finally {
            c.disconnect();
        }
        return out;
    }

    /** Download the APK and SHA256SUMS, refuse unless hashes match and the APK is this app with a higher versionCode. */
    static File fetchVerified(Context ctx, UpdateLogic.Result r, String token, Progress progress) throws IOException {
        String apk = null;
        for (String n : r.assets.keySet()) if (n.endsWith(".apk")) apk = n;
        String sums = r.assets.containsKey("SHA256SUMS") ? "SHA256SUMS" : r.assets.containsKey("SHA256SUMS.txt") ? "SHA256SUMS.txt" : null;
        if (apk == null || sums == null) throw new IOException("The release has no APK or no SHA256SUMS asset");
        File sumsFile = download(ctx, r.assets.get(sums), token, sums, null);
        String text = new String(java.nio.file.Files.readAllBytes(sumsFile.toPath()), StandardCharsets.UTF_8);
        String expected = UpdateLogic.parseSums(text).get(apk);
        File file = download(ctx, r.assets.get(apk), token, apk, progress);
        UpdateLogic.verify(file, expected);
        PackageInfo info = ctx.getPackageManager().getPackageArchiveInfo(file.getPath(), 0);
        PackageInfo mine;
        try {
            mine = ctx.getPackageManager().getPackageInfo(ctx.getPackageName(), 0);
        } catch (android.content.pm.PackageManager.NameNotFoundException e) {
            throw new IOException(e);
        }
        if (info == null || !ctx.getPackageName().equals(info.packageName) || info.getLongVersionCode() <= mine.getLongVersionCode()) {
            //noinspection ResultOfMethodCallIgnored
            file.delete();
            throw new IOException("The APK is not a newer build of this app");
        }
        return file;
    }

    /** Stream the verified APK into a PackageInstaller session; the system asks the user to confirm. App data is never touched. */
    static void install(Activity a, File apk) throws IOException {
        PackageInstaller pi = a.getPackageManager().getPackageInstaller();
        PackageInstaller.SessionParams params = new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL);
        int id = pi.createSession(params);
        activeSession = id;
        try (PackageInstaller.Session s = pi.openSession(id); InputStream in = new java.io.FileInputStream(apk);
             OutputStream out = s.openWrite("yasforma.apk", 0, apk.length())) {
            byte[] buf = new byte[1 << 16];
            for (int n; (n = in.read(buf)) > 0; ) out.write(buf, 0, n);
            s.fsync(out);
            Intent cb = new Intent(ACTION_STATUS).setPackage(a.getPackageName());
            int flags = PendingIntent.FLAG_UPDATE_CURRENT | (Build.VERSION.SDK_INT >= 31 ? PendingIntent.FLAG_MUTABLE : 0);
            s.commit(PendingIntent.getBroadcast(a, id, cb, flags).getIntentSender());
        }
    }

    // ---- token in an Android-Keystore-backed AES-GCM envelope (platform APIs only) ----
    private static final String ALIAS = "yasora-update-token";

    private static SecretKey key() throws Exception {
        KeyStore ks = KeyStore.getInstance("AndroidKeyStore");
        ks.load(null);
        if (!ks.containsAlias(ALIAS)) {
            KeyGenerator g = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore");
            g.init(new KeyGenParameterSpec.Builder(ALIAS, KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
                    .setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build());
            return g.generateKey();
        }
        return (SecretKey) ks.getKey(ALIAS, null);
    }

    static void putToken(SharedPreferences p, String token) {
        try {
            if (token == null || token.trim().isEmpty()) {
                p.edit().remove("token").apply();
                return;
            }
            Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
            c.init(Cipher.ENCRYPT_MODE, key());
            byte[] ct = c.doFinal(token.trim().getBytes(StandardCharsets.UTF_8));
            p.edit().putString("token", Base64.encodeToString(c.getIV(), Base64.NO_WRAP) + ":" + Base64.encodeToString(ct, Base64.NO_WRAP)).apply();
        } catch (Exception e) {
            p.edit().remove("token").apply();
        }
    }

    static String getToken(SharedPreferences p) {
        try {
            String v = p.getString("token", null);
            if (v == null) return null;
            String[] parts = v.split(":");
            Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
            c.init(Cipher.DECRYPT_MODE, key(), new GCMParameterSpec(128, Base64.decode(parts[0], Base64.NO_WRAP)));
            return new String(c.doFinal(Base64.decode(parts[1], Base64.NO_WRAP)), StandardCharsets.UTF_8);
        } catch (Exception e) {
            return null;
        }
    }

    static Map<String, String> noAssets() {
        return java.util.Collections.emptyMap();
    }
}
