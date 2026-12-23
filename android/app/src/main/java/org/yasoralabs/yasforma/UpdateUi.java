package org.yasoralabs.yasforma;

import android.app.Dialog;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.drawable.ColorDrawable;
import android.net.Uri;
import android.provider.Settings;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.Switch;
import android.widget.TextView;
import java.io.File;

/** Jasmine Glass update screens: the Updates tab and the "update available" dialog. */
final class UpdateUi {
    private final MainActivity a;
    private final SharedPreferences prefs;
    private TextView status;
    private Button check;

    UpdateUi(MainActivity activity) {
        a = activity;
        prefs = a.getSharedPreferences("updates", 0);
    }

    private TextView text(String s, int sp, int color) {
        TextView t = new TextView(a);
        t.setText(s);
        t.setTextSize(sp);
        t.setTextColor(color);
        return t;
    }

    View buildPane() {
        LinearLayout card = new LinearLayout(a);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setPaddingRelative(a.dp(20), a.dp(20), a.dp(20), a.dp(20));
        card.setBackground(a.cardSurface(MainActivity.COLOR_SURFACE, MainActivity.COLOR_BORDER, 28));
        card.addView(text("Updates", 22, MainActivity.COLOR_TEXT));
        TextView ver = text("YasForma " + BuildConfig.VERSION_NAME + " · releases from github.com/" + UpdateLogic.REPO, 13, MainActivity.COLOR_MUTED);
        card.addView(ver, margin(4, 16));
        card.addView(toggle("Check for updates automatically (at most once a day)", "auto", true));
        card.addView(toggle("Include beta releases", "beta", false));
        card.addView(text("Access token for private repositories (read-only, optional)", 12, MainActivity.COLOR_MUTED), margin(16, 6));
        EditText token = new EditText(a);
        token.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        token.setHint(UpdateInstaller.getToken(prefs) != null ? "Token saved (enter a new one to replace)" : "ghp_…");
        token.setTextColor(MainActivity.COLOR_TEXT);
        token.setHintTextColor(MainActivity.COLOR_MUTED);
        token.setBackground(a.cardSurface(MainActivity.COLOR_RAISED, MainActivity.COLOR_BORDER, 14));
        token.setPaddingRelative(a.dp(14), a.dp(10), a.dp(14), a.dp(10));
        card.addView(token, new LinearLayout.LayoutParams(-1, a.dp(48)));
        Button save = a.styledButton("Save token", false);
        save.setOnClickListener(v -> {
            UpdateInstaller.putToken(prefs, token.getText().toString());
            token.setText("");
            status.setText(token.getText().length() == 0 && UpdateInstaller.getToken(prefs) == null ? "Token removed" : "Token saved in the Android Keystore");
        });
        card.addView(save, margin(8, 0, a.dp(44)));
        status = text("", 13, MainActivity.COLOR_SECONDARY);
        card.addView(status, margin(12, 12));
        check = a.styledButton("Check for updates", true);
        check.setOnClickListener(v -> runCheck(true));
        card.addView(check, new LinearLayout.LayoutParams(-1, a.dp(44)));
        ScrollView sv = new ScrollView(a);
        sv.addView(card);
        return sv;
    }

    private LinearLayout.LayoutParams margin(int top, int bottom) {
        return margin(top, bottom, -2);
    }

    private LinearLayout.LayoutParams margin(int top, int bottom, int height) {
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-1, height);
        p.topMargin = a.dp(top);
        p.bottomMargin = a.dp(bottom);
        return p;
    }

    private Switch toggle(String label, String key, boolean def) {
        Switch s = new Switch(a);
        s.setText(label);
        s.setTextColor(MainActivity.COLOR_TEXT);
        s.setTextSize(14);
        s.setChecked(prefs.getBoolean(key, def));
        s.setMinHeight(a.dp(48));
        int[][] states = {{android.R.attr.state_checked}, {}};
        s.setThumbTintList(new android.content.res.ColorStateList(states, new int[] {MainActivity.COLOR_ACCENT, MainActivity.COLOR_MUTED}));
        s.setTrackTintList(new android.content.res.ColorStateList(states, new int[] {MainActivity.COLOR_BORDER_STRONG, MainActivity.COLOR_BORDER}));
        s.setOnCheckedChangeListener((b, on) -> prefs.edit().putBoolean(key, on).apply());
        return s;
    }

    /** Launch check: at most once per 24h unless manual. Offline/failed auto checks stay silent. */
    void runCheck(boolean manual) {
        boolean auto = prefs.getBoolean("auto", true);
        if (!manual && !UpdateLogic.shouldCheck(auto, prefs.getLong("last", 0), System.currentTimeMillis())) return;
        if (manual) {
            status.setText("Checking…");
            check.setEnabled(false);
        }
        String token = UpdateInstaller.getToken(prefs);
        boolean beta = prefs.getBoolean("beta", false);
        a.executor().execute(() -> {
            UpdateLogic.Result r = UpdateLogic.check(UpdateInstaller::get, token, beta, BuildConfig.VERSION_NAME);
            a.runOnUiThread(() -> {
                if (r.status != UpdateLogic.Status.OFFLINE) prefs.edit().putLong("last", System.currentTimeMillis()).apply();
                if (manual) {
                    check.setEnabled(true);
                    status.setText(r.message());
                }
                if (UpdateLogic.worthProposing(r, prefs.getString("skipped", ""), manual) && !a.isFinishing()) showPrompt(r, token);
            });
        });
    }

    void showPrompt(UpdateLogic.Result r, String token) {
        Dialog d = new Dialog(a);
        d.requestWindowFeature(1);
        d.getWindow().setBackgroundDrawable(new ColorDrawable(Color.TRANSPARENT));
        LinearLayout card = new LinearLayout(a);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setPaddingRelative(a.dp(24), a.dp(24), a.dp(24), a.dp(20));
        card.setBackground(a.cardSurface(MainActivity.COLOR_SURFACE, MainActivity.COLOR_BORDER_STRONG, 28));
        card.addView(text("Update available", 24, MainActivity.COLOR_TEXT));
        card.addView(text(BuildConfig.VERSION_NAME + "  →  " + r.version, 15, MainActivity.COLOR_ACCENT), margin(4, 12));
        TextView notes = text(r.notes.trim().isEmpty() ? "No release notes." : r.notes.trim(), 13, MainActivity.COLOR_SECONDARY);
        notes.setBackground(a.cardSurface(MainActivity.COLOR_PREVIEW, MainActivity.COLOR_BORDER, 16));
        notes.setPaddingRelative(a.dp(14), a.dp(10), a.dp(14), a.dp(10));
        ScrollView ns = new ScrollView(a);
        ns.addView(notes);
        card.addView(ns, new LinearLayout.LayoutParams(-1, a.dp(150)));
        TextView st = text("Your documents and settings are kept: this installs over the same app with the same signing key.", 12, MainActivity.COLOR_MUTED);
        card.addView(st, margin(12, 8));
        ProgressBar bar = new ProgressBar(a, null, android.R.attr.progressBarStyleHorizontal);
        bar.setMax(100);
        card.addView(bar, margin(0, 12));
        Button now = a.styledButton("Update now", true);
        Button later = a.styledButton("Later", false);
        Button skip = a.styledButton("Skip this version", false);
        for (Button b : new Button[] {now, later, skip}) card.addView(b, margin(0, 8, a.dp(44)));
        later.setOnClickListener(v -> d.dismiss());
        skip.setOnClickListener(v -> {
            prefs.edit().putString("skipped", r.version).apply();
            d.dismiss();
        });
        now.setOnClickListener(v -> {
            if (!a.getPackageManager().canRequestPackageInstalls()) {
                st.setText("Allow YasForma to install updates in the next screen (Install unknown apps), then tap Update now again.");
                a.startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:" + a.getPackageName())));
                return;
            }
            now.setEnabled(false);
            skip.setEnabled(false);
            st.setText("Downloading and verifying…");
            a.executor().execute(() -> {
                try {
                    File apk = UpdateInstaller.fetchVerified(a, r, token, (done, total) -> {
                        if (total > 0) a.runOnUiThread(() -> bar.setProgress((int) (100 * done / total)));
                    });
                    a.runOnUiThread(() -> st.setText("Verified. Confirm the installation in the system dialog."));
                    UpdateInstaller.install(a, apk);
                } catch (Exception e) {
                    a.runOnUiThread(() -> {
                        st.setText("Update stopped, nothing was changed: " + e.getMessage());
                        now.setEnabled(true);
                        skip.setEnabled(true);
                    });
                }
            });
        });
        d.setContentView(card, new ViewGroup.LayoutParams(a.dp(340), -2));
        d.show();
        card.setGravity(Gravity.CENTER_HORIZONTAL);
    }
}
