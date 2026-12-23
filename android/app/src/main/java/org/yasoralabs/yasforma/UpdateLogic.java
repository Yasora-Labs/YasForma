package org.yasoralabs.yasforma;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.URI;
import java.security.MessageDigest;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Pure update logic (no Android classes) so it can be unit-tested with the HTTP layer mocked. */
final class UpdateLogic {
    static final String REPO = "Yasora-Labs/YasForma"; // configurable: owner/repo
    static final String API = "https://api.github.com";
    static final String USER_AGENT = "YasoraUpdater/1"; // generic on purpose
    static final long CHECK_INTERVAL_MS = 24L * 3600 * 1000;
    static final String PRIVATE_MESSAGE = "Updates unavailable: repository is private, add an access token in Settings";
    static final long MAX_DOWNLOAD = 200L << 20;

    enum Status { AVAILABLE, CURRENT, PRIVATE, BAD_TOKEN, OFFLINE }

    interface Http {
        Response get(String url, String token, String accept) throws IOException;
    }

    static final class Response {
        final int code;
        final String body;
        final String rateRemaining;

        Response(int code, String body, String rateRemaining) {
            this.code = code;
            this.body = body;
            this.rateRemaining = rateRemaining;
        }
    }

    static final class Result {
        final Status status;
        final String version;
        final String notes;
        final Map<String, String> assets;

        Result(Status status, String version, String notes, Map<String, String> assets) {
            this.status = status;
            this.version = version;
            this.notes = notes;
            this.assets = assets;
        }

        String message() {
            switch (status) {
                case PRIVATE: return PRIVATE_MESSAGE;
                case BAD_TOKEN: return "The access token was rejected or cannot read this repository";
                case CURRENT: return "YasForma is up to date";
                case AVAILABLE: return "Update available: " + version;
                default: return "Could not reach GitHub. Check your connection.";
            }
        }
    }

    private static final Pattern SEMVER = Pattern.compile("v?(\\d+)\\.(\\d+)\\.(\\d+)(?:-([0-9A-Za-z.\\-]+))?(?:\\+.*)?");

    private UpdateLogic() {}

    /** Negative, zero or positive like compareTo; throws IllegalArgumentException for non-semver text. */
    static int compare(String a, String b) {
        Matcher x = parse(a), y = parse(b);
        for (int i = 1; i <= 3; i++) {
            int c = Long.compare(Long.parseLong(x.group(i)), Long.parseLong(y.group(i)));
            if (c != 0) return c;
        }
        String p = x.group(4), q = y.group(4);
        if (p == null || q == null) return p == null ? (q == null ? 0 : 1) : -1; // a release outranks its prereleases
        String[] ps = p.split("\\."), qs = q.split("\\.");
        for (int i = 0; i < Math.min(ps.length, qs.length); i++) {
            boolean pn = ps[i].matches("\\d+"), qn = qs[i].matches("\\d+");
            int c = pn && qn ? Long.compare(Long.parseLong(ps[i]), Long.parseLong(qs[i]))
                    : pn != qn ? (pn ? -1 : 1) : ps[i].compareTo(qs[i]);
            if (c != 0) return c;
        }
        return Integer.compare(ps.length, qs.length);
    }

    private static Matcher parse(String s) {
        Matcher m = SEMVER.matcher(s.trim());
        if (!m.matches()) throw new IllegalArgumentException("not a semantic version: " + s);
        return m;
    }

    static boolean isNewer(String candidate, String installed) {
        try {
            return compare(candidate, installed) > 0;
        } catch (IllegalArgumentException e) {
            return false;
        }
    }

    static boolean shouldCheck(boolean auto, long lastCheckMs, long nowMs) {
        return auto && nowMs - lastCheckMs >= CHECK_INTERVAL_MS;
    }

    static boolean worthProposing(Result r, String skipped, boolean manual) {
        return r.status == Status.AVAILABLE && (manual || !r.version.equals(skipped));
    }

    /** HTTPS only, and only this repo's release assets (signed CDN hosts are reached by redirect). */
    static boolean allowedAssetUrl(String url) {
        try {
            URI u = URI.create(url);
            if (!"https".equals(u.getScheme()) || u.getHost() == null) return false;
            String host = u.getHost(), path = u.getPath() == null ? "" : u.getPath();
            if (host.equals("github.com")) return path.startsWith("/" + REPO + "/releases/download/");
            if (host.equals("api.github.com")) return path.startsWith("/repos/" + REPO + "/releases/assets/");
            return false;
        } catch (IllegalArgumentException e) {
            return false;
        }
    }

    static boolean allowedRedirect(String url) {
        try {
            URI u = URI.create(url);
            String h = u.getHost() == null ? "" : u.getHost();
            return "https".equals(u.getScheme()) && (h.equals("github.com") || h.equals("api.github.com") || h.endsWith(".githubusercontent.com"));
        } catch (IllegalArgumentException e) {
            return false;
        }
    }

    static Result check(Http http, String token, boolean beta, String installed) {
        String url = API + "/repos/" + REPO + "/releases" + (beta ? "?per_page=20" : "/latest");
        Response r;
        try {
            r = http.get(url, token, "application/vnd.github+json");
        } catch (IOException e) {
            return new Result(Status.OFFLINE, "", "", null);
        }
        boolean denied = r.code == 401 || r.code == 404 || (r.code == 403 && !"0".equals(r.rateRemaining));
        if (denied) {
            // A public repo without releases also answers 404 on /releases/latest: probe the repo itself to tell them apart.
            if (token == null && r.code == 404) {
                try {
                    if (http.get(API + "/repos/" + REPO, null, "application/vnd.github+json").code == 200) return new Result(Status.CURRENT, "", "", null);
                } catch (IOException e) {
                    return new Result(Status.OFFLINE, "", "", null);
                }
            }
            return new Result(token == null ? Status.PRIVATE : Status.BAD_TOKEN, "", "", null);
        }
        if (r.code != 200) return new Result(Status.OFFLINE, "", "", null);
        JsonObject best = null;
        try {
            JsonElement root = JsonParser.parseString(r.body);
            JsonArray list = new JsonArray();
            if (root.isJsonArray()) list = root.getAsJsonArray(); else list.add(root);
            for (JsonElement e : list) {
                if (!e.isJsonObject()) continue;
                JsonObject o = e.getAsJsonObject();
                if (flag(o, "draft") || (flag(o, "prerelease") && !beta) || !o.has("tag_name")) continue;
                try {
                    if (best == null || compare(o.get("tag_name").getAsString(), best.get("tag_name").getAsString()) > 0) best = o;
                } catch (IllegalArgumentException ignored) {
                    // non-semver tag: skip
                }
            }
            if (best == null) return new Result(Status.CURRENT, "", "", null);
            String version = best.get("tag_name").getAsString().replaceFirst("^v", "");
            if (!isNewer(version, installed)) return new Result(Status.CURRENT, version, "", null);
            Map<String, String> assets = new LinkedHashMap<>();
            if (best.has("assets")) {
                for (JsonElement a : best.getAsJsonArray("assets")) {
                    JsonObject ao = a.getAsJsonObject();
                    // Private assets need the API URL plus token; public ones use the plain download URL.
                    JsonElement link = ao.get(token != null ? "url" : "browser_download_url");
                    if (ao.has("name") && link != null && allowedAssetUrl(link.getAsString())) assets.put(ao.get("name").getAsString(), link.getAsString());
                }
            }
            String notes = best.has("body") && !best.get("body").isJsonNull() ? best.get("body").getAsString() : "";
            return new Result(Status.AVAILABLE, version, notes.length() > 4000 ? notes.substring(0, 4000) : notes, assets);
        } catch (RuntimeException e) {
            return new Result(Status.OFFLINE, "", "", null);
        }
    }

    private static boolean flag(JsonObject o, String k) {
        return o.has(k) && !o.get(k).isJsonNull() && o.get(k).getAsBoolean();
    }

    static Map<String, String> parseSums(String text) {
        Map<String, String> out = new LinkedHashMap<>();
        Pattern p = Pattern.compile("([0-9a-fA-F]{64})\\s+\\*?(.+)");
        for (String line : text.split("\\r?\\n")) {
            Matcher m = p.matcher(line.trim());
            if (m.matches()) out.put(new File(m.group(2)).getName(), m.group(1).toLowerCase(Locale.ROOT));
        }
        return out;
    }

    static String sha256(File f) throws IOException {
        try (InputStream in = new FileInputStream(f)) {
            MessageDigest d = MessageDigest.getInstance("SHA-256");
            byte[] buf = new byte[1 << 16];
            for (int n; (n = in.read(buf)) > 0; ) d.update(buf, 0, n);
            StringBuilder sb = new StringBuilder();
            for (byte b : d.digest()) sb.append(String.format("%02x", b));
            return sb.toString();
        } catch (java.security.NoSuchAlgorithmException e) {
            throw new IOException(e);
        }
    }

    /** Refuse (and delete) on mismatch. */
    static void verify(File f, String expected) throws IOException {
        if (expected == null || !sha256(f).equalsIgnoreCase(expected)) {
            //noinspection ResultOfMethodCallIgnored
            f.delete();
            throw new IOException("SHA256 mismatch: the download was discarded");
        }
    }
}
