package org.yasoralabs.yasforma;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.PackageInstaller;
import android.os.Build;
import android.database.Cursor;
import android.content.res.ColorStateList;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.provider.OpenableColumns;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** No INTERNET permission; user-selected SAF file in, SAF .md out. */
public final class MainActivity extends Activity {
    private static final int PICK_DOCUMENT = 101;
    private static final int SAVE_MARKDOWN = 102;

    // Yasora Design System v0.4.0 Midnight tokens (navy-grey, as in YasMemora); accent = DS v0.5.0 lilac (DS commit 169a708)
    static final int COLOR_BG = Color.rgb(14, 14, 22);
    static final int COLOR_SURFACE = Color.rgb(21, 21, 31);
    static final int COLOR_PREVIEW = Color.rgb(11, 11, 18);
    static final int COLOR_BORDER = Color.rgb(43, 43, 59);
    static final int COLOR_BORDER_STRONG = Color.rgb(58, 58, 78);
    static final int COLOR_RAISED = Color.rgb(30, 30, 43);
    static final int COLOR_TEXT = Color.rgb(242, 242, 247);
    static final int COLOR_SECONDARY = Color.rgb(192, 192, 206);
    static final int COLOR_MUTED = Color.rgb(147, 147, 166);
    static final int COLOR_ACCENT = Color.rgb(189, 180, 234);
    private static final int COLOR_ACCENT_INK = Color.rgb(27, 27, 26);

    private final ExecutorService executor = Executors.newSingleThreadExecutor();
    private UpdateUi updateUi;
    private Button tabUpdates;
    private View[] panes;

    ExecutorService executor() {
        return executor;
    }
    private TextView status;
    private TextView preview;
    private Button saveButton;
    private Button shareButton;
    private Button tabConvert;
    private Button tabPreview;
    private ProgressBar progress;
    private String markdown = "";
    private String filename = "document";

    @Override
    public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().setStatusBarColor(COLOR_BG);
        getWindow().setNavigationBarColor(COLOR_BG);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPaddingRelative(dp(20), dp(24), dp(20), dp(20));
        root.setBackgroundColor(COLOR_BG);

        boolean bottomNav = NavLayout.atBottom(getResources().getConfiguration().screenWidthDp);
        TextView header = new TextView(this);
        header.setText("Convert documents");
        header.setTextSize(32);
        header.setTextColor(COLOR_TEXT);
        root.addView(header, new LinearLayout.LayoutParams(-1, -2));
        TextView description = new TextView(this);
        description.setText("Offline Android companion. Your files never leave this device.");
        description.setTextSize(14);
        description.setTextColor(COLOR_MUTED);
        LinearLayout.LayoutParams descParams = new LinearLayout.LayoutParams(-1, -2);
        descParams.topMargin = dp(4);
        descParams.bottomMargin = dp(20);
        root.addView(description, descParams);

        // Convert tab: controls card + status
        LinearLayout convertPane = new LinearLayout(this);
        convertPane.setOrientation(LinearLayout.VERTICAL);
        LinearLayout card = new LinearLayout(this);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setPaddingRelative(dp(20), dp(20), dp(20), dp(20));
        card.setBackground(cardSurface(COLOR_SURFACE, COLOR_BORDER, 28));
        LinearLayout.LayoutParams cardParams = new LinearLayout.LayoutParams(-1, -2);
        cardParams.bottomMargin = dp(16);

        Button choose = styledButton("Choose document", true);
        choose.setOnClickListener(v -> chooseDocument());
        LinearLayout.LayoutParams chooseParams = new LinearLayout.LayoutParams(-1, dp(44));
        chooseParams.bottomMargin = dp(8);
        card.addView(choose, chooseParams);

        LinearLayout rowActions = new LinearLayout(this);
        rowActions.setOrientation(LinearLayout.HORIZONTAL);
        LinearLayout.LayoutParams rowParams = new LinearLayout.LayoutParams(-1, -2);
        rowParams.bottomMargin = dp(8);

        saveButton = styledButton("Save .md", false);
        saveButton.setEnabled(false);
        saveButton.setOnClickListener(v -> saveMarkdown());
        LinearLayout.LayoutParams halfLeft = new LinearLayout.LayoutParams(0, dp(40), 1);
        halfLeft.setMarginEnd(dp(8));
        rowActions.addView(saveButton, halfLeft);

        shareButton = styledButton("Share", false);
        shareButton.setEnabled(false);
        shareButton.setOnClickListener(v -> shareMarkdown());
        rowActions.addView(shareButton, new LinearLayout.LayoutParams(0, dp(40), 1));
        card.addView(rowActions, rowParams);

        Button updates = styledButton("Check releases on GitHub", false);
        updates.setOnClickListener(v -> {
            Intent browser = new Intent(Intent.ACTION_VIEW,
                    Uri.parse("https://github.com/Yasora-Labs/YasForma/releases/latest"));
            try {
                startActivity(browser);
            } catch (ActivityNotFoundException ex) {
                Toast.makeText(this, "No browser available", Toast.LENGTH_LONG).show();
            }
        });
        card.addView(updates, new LinearLayout.LayoutParams(-1, dp(40)));
        convertPane.addView(card, cardParams);

        progress = new ProgressBar(this);
        progress.setVisibility(View.GONE);
        convertPane.addView(progress);

        LinearLayout statusRow = new LinearLayout(this);
        statusRow.setOrientation(LinearLayout.HORIZONTAL);
        statusRow.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout.LayoutParams statusRowParams = new LinearLayout.LayoutParams(-1, -2);
        statusRowParams.bottomMargin = dp(12);

        View dot = new View(this);
        GradientDrawable dotBg = new GradientDrawable();
        dotBg.setShape(GradientDrawable.OVAL);
        dotBg.setColor(COLOR_ACCENT);
        dot.setBackground(dotBg);
        LinearLayout.LayoutParams dotParams = new LinearLayout.LayoutParams(dp(8), dp(8));
        dotParams.setMarginEnd(dp(8));
        statusRow.addView(dot, dotParams);

        status = new TextView(this);
        status.setText("Ready · TXT, MD, HTML, CSV, JSON, XML, DOCX, PPTX, XLSX");
        status.setTextSize(12);
        status.setTextColor(COLOR_MUTED);
        statusRow.addView(status, new LinearLayout.LayoutParams(0, -2, 1));
        convertPane.addView(statusRow, statusRowParams);

        // Preview surface
        ScrollView scroll = new ScrollView(this);
        scroll.setBackground(cardSurface(COLOR_PREVIEW, COLOR_BORDER, 28));
        scroll.setPaddingRelative(dp(20), dp(16), dp(20), dp(16));
        preview = new TextView(this);
        preview.setTextSize(13);
        preview.setTypeface(Typeface.MONOSPACE);
        preview.setTextColor(COLOR_TEXT);
        preview.setTextIsSelectable(true);
        preview.setTextDirection(View.TEXT_DIRECTION_FIRST_STRONG); // Persian/Arabic paragraphs render RTL
        preview.setText("Choose a file to preview its Markdown. Original files stay unchanged.\n\nPDF and image OCR are not included in this offline Android companion.");
        scroll.addView(preview);

        // Both panes share the area between the header and the nav bar.
        FrameLayout content = new FrameLayout(this);
        content.addView(convertPane);
        content.addView(scroll);
        updateUi = new UpdateUi(this);
        View updatesPane = updateUi.buildPane();
        content.addView(updatesPane);
        panes = new View[] {convertPane, scroll, updatesPane};
        root.addView(content, new LinearLayout.LayoutParams(-1, 0, 1));
        // Floating glass pill (YasMemora): mark + name on wide screens, icon+label tabs; bottom pill on phones.
        LinearLayout nav = new LinearLayout(this);
        nav.setOrientation(LinearLayout.HORIZONTAL);
        nav.setGravity(Gravity.CENTER_VERTICAL);
        nav.setPaddingRelative(dp(8), dp(8), dp(8), dp(8));
        nav.setBackground(cardSurface(COLOR_SURFACE, COLOR_BORDER, 32));
        if (!bottomNav) {
            ImageView mark = new ImageView(this);
            mark.setImageResource(R.drawable.yasforma_icon);
            LinearLayout.LayoutParams markParams = new LinearLayout.LayoutParams(dp(32), dp(32));
            markParams.setMarginStart(dp(8));
            markParams.setMarginEnd(dp(8));
            nav.addView(mark, markParams);
            TextView name = new TextView(this);
            name.setText("YasForma");
            name.setTextSize(16);
            name.setTextColor(COLOR_TEXT);
            LinearLayout.LayoutParams nameParams = new LinearLayout.LayoutParams(-2, -2);
            nameParams.setMarginEnd(dp(16));
            nav.addView(name, nameParams);
        }
        tabConvert = styledButton("Convert", false);
        tabPreview = styledButton("Preview", false);
        tabUpdates = styledButton("Updates", false);
        tabUpdates.setCompoundDrawablesRelativeWithIntrinsicBounds(R.drawable.ic_update, 0, 0, 0);
        tabConvert.setCompoundDrawablesRelativeWithIntrinsicBounds(R.drawable.ic_convert, 0, 0, 0);
        tabPreview.setCompoundDrawablesRelativeWithIntrinsicBounds(R.drawable.ic_preview, 0, 0, 0);
        for (Button t : new Button[] {tabConvert, tabPreview, tabUpdates}) {
            t.setCompoundDrawablePadding(dp(6));
            t.setPaddingRelative(dp(12), 0, dp(14), 0);
        }
        tabConvert.setOnClickListener(v -> showTab(0));
        tabPreview.setOnClickListener(v -> showTab(1));
        tabUpdates.setOnClickListener(v -> showTab(2));
        LinearLayout.LayoutParams tabParams = new LinearLayout.LayoutParams(-2, dp(44));
        tabParams.setMarginEnd(dp(4));
        nav.addView(tabConvert, tabParams);
        nav.addView(tabPreview, tabParams);
        nav.addView(tabUpdates, new LinearLayout.LayoutParams(-2, dp(44)));
        showTab(0);
        LinearLayout.LayoutParams navParams = new LinearLayout.LayoutParams(-2, -2);
        navParams.gravity = Gravity.CENTER_HORIZONTAL;
        if (bottomNav) {
            navParams.topMargin = dp(12);
            root.addView(nav, navParams);
        } else {
            navParams.bottomMargin = dp(16);
            root.addView(nav, 0, navParams);
        }

        setContentView(root);
        acceptShareIntent(getIntent());
        updateUi.runCheck(false);
        IntentFilter filter = new IntentFilter(UpdateInstaller.ACTION_STATUS);
        if (Build.VERSION.SDK_INT >= 33) registerReceiver(installStatus, filter, UpdateInstaller.PERMISSION, null, Context.RECEIVER_NOT_EXPORTED);
        else registerReceiver(installStatus, filter, UpdateInstaller.PERMISSION, null);
    }

    // PackageInstaller asks us to launch the system confirmation; failures are reported, app data is never touched.
    private final BroadcastReceiver installStatus = new BroadcastReceiver() {
        @Override
        public void onReceive(Context context, Intent intent) {
            if (intent.getIntExtra(PackageInstaller.EXTRA_SESSION_ID, -2) != UpdateInstaller.activeSession) return;
            int code = intent.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE);
            if (code == PackageInstaller.STATUS_PENDING_USER_ACTION) {
                Intent confirm = intent.getParcelableExtra(Intent.EXTRA_INTENT);
                if (confirm == null) return;
                // Only ever launch a system package-installer screen, never a URI-granting or third-party intent.
                confirm.setFlags(confirm.getFlags() & ~(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_WRITE_URI_PERMISSION
                        | Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION | Intent.FLAG_GRANT_PREFIX_URI_PERMISSION));
                android.content.pm.ResolveInfo ri = getPackageManager().resolveActivity(confirm, 0);
                if (ri != null && ri.activityInfo != null && (ri.activityInfo.applicationInfo.flags & android.content.pm.ApplicationInfo.FLAG_SYSTEM) != 0) {
                    startActivity(confirm);
                }
            } else if (code != PackageInstaller.STATUS_SUCCESS) {
                Toast.makeText(MainActivity.this, "Update not installed: " + intent.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE), Toast.LENGTH_LONG).show();
            }
        }
    };

    private void showTab(int index) {
        for (int i = 0; i < panes.length; i++) panes[i].setVisibility(i == index ? View.VISIBLE : View.GONE);
        if (tabConvert == null) return;
        styleTab(tabConvert, index == 0);
        styleTab(tabPreview, index == 1);
        styleTab(tabUpdates, index == 2);
    }

    private void styleTab(Button tab, boolean selected) {
        tab.setSelected(selected);
        int ink = selected ? COLOR_TEXT : COLOR_SECONDARY;
        tab.setTextColor(ink);
        tab.setCompoundDrawableTintList(ColorStateList.valueOf(ink));
        tab.setBackground(cardSurface(selected ? COLOR_RAISED : COLOR_SURFACE, selected ? COLOR_BORDER_STRONG : COLOR_SURFACE, 22));
    }

    GradientDrawable cardSurface(int fill, int stroke, int radiusDp) {
        GradientDrawable d = new GradientDrawable();
        d.setColor(fill);
        d.setCornerRadius(dp(radiusDp));
        d.setStroke(dp(1), stroke);
        return d;
    }

    // Outlined pill (or accent-filled for the primary action); dimmed text when disabled.
    Button styledButton(String label, boolean primary) {
        Button b = new Button(this);
        b.setText(label);
        b.setAllCaps(false);
        b.setTextSize(14);
        b.setStateListAnimator(null);
        int on = primary ? COLOR_ACCENT_INK : COLOR_TEXT;
        b.setTextColor(new ColorStateList(new int[][] {{-android.R.attr.state_enabled}, {}}, new int[] {COLOR_MUTED, on}));
        b.setBackground(primary ? cardSurface(COLOR_ACCENT, COLOR_ACCENT, 14) : cardSurface(COLOR_SURFACE, COLOR_BORDER_STRONG, 14));
        return b;
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        acceptShareIntent(intent);
    }

    private void acceptShareIntent(Intent intent) {
        if (intent == null || !Intent.ACTION_SEND.equals(intent.getAction())) return;
        Uri shared = intent.getParcelableExtra(Intent.EXTRA_STREAM);
        if (shared != null) {
            convertUri(shared);
        } else {
            CharSequence text = intent.getCharSequenceExtra(Intent.EXTRA_TEXT);
            if (text != null) {
                markdown = "# Shared text\n\n" + text.toString();
                filename = "shared-text";
                preview.setText(markdown);
                status.setText("Text received; ready to save as Markdown");
                saveButton.setEnabled(true);
                shareButton.setEnabled(true);
            }
        }
    }

    int dp(int x) {
        return Math.round(x * getResources().getDisplayMetrics().density);
    }

    private void chooseDocument() {
        Intent picker = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        picker.setType("*/*");
        picker.addCategory(Intent.CATEGORY_OPENABLE);
        startActivityForResult(picker, PICK_DOCUMENT);
    }

    private void saveMarkdown() {
        if (markdown.isEmpty()) return;
        Intent save = new Intent(Intent.ACTION_CREATE_DOCUMENT);
        save.addCategory(Intent.CATEGORY_OPENABLE);
        save.setType("text/markdown");
        save.putExtra(Intent.EXTRA_TITLE, filename + ".md");
        startActivityForResult(save, SAVE_MARKDOWN);
    }

    private void shareMarkdown() {
        if (markdown.isEmpty()) return;
        if (markdown.length() > 100000) {
            Toast.makeText(this, "Too large for text sharing; use Save .md instead.", Toast.LENGTH_LONG).show();
            return;
        }
        Intent intent = new Intent(Intent.ACTION_SEND);
        intent.setType("text/plain");
        intent.putExtra(Intent.EXTRA_TEXT, markdown);
        startActivity(Intent.createChooser(intent, "Share Markdown"));
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent result) {
        super.onActivityResult(requestCode, resultCode, result);
        if (resultCode != RESULT_OK || result == null || result.getData() == null) return;
        Uri uri = result.getData();
        if (requestCode == PICK_DOCUMENT) {
            convertUri(uri);
        } else if (requestCode == SAVE_MARKDOWN) {
            final String snapshot = markdown;
            executor.execute(() -> {
                try (OutputStream out = getContentResolver().openOutputStream(uri, "w")) {
                    if (out == null) throw new IllegalArgumentException("Could not save output.");
                    out.write(snapshot.getBytes(StandardCharsets.UTF_8));
                    out.flush();
                    runOnUiThread(() -> status.setText("Saved Markdown"));
                } catch (Exception ex) {
                    runOnUiThread(() -> status.setText("Save failed: " + ex.getMessage()));
                }
            });
        }
    }

    private void convertUri(Uri uri) {
        filename = getDisplayName(uri);
        final String currentFile = filename;
        progress.setVisibility(View.VISIBLE);
        status.setText("Converting " + currentFile + " locally...");
        saveButton.setEnabled(false);
        shareButton.setEnabled(false);
        markdown = "";
        executor.execute(() -> {
            try (InputStream in = getContentResolver().openInputStream(uri)) {
                if (in == null) throw new IllegalArgumentException("Could not open selected document.");
                byte[] bytes = readBounded(in);
                String resultMd = DocumentConverter.convert(currentFile, bytes);
                runOnUiThread(() -> {
                    markdown = resultMd;
                    status.setText("Converted " + currentFile);
                    preview.setText(resultMd);
                    progress.setVisibility(View.GONE);
                    saveButton.setEnabled(true);
                    shareButton.setEnabled(true);
                });
            } catch (Exception ex) {
                runOnUiThread(() -> {
                    status.setText("Conversion failed: " + ex.getMessage());
                    progress.setVisibility(View.GONE);
                    preview.setText("No output created.\n" + ex.getMessage());
                });
            }
        });
    }

    private String getDisplayName(Uri uri) {
        try (Cursor c = getContentResolver().query(uri, new String[]{OpenableColumns.DISPLAY_NAME}, null, null, null)) {
            if (c != null && c.moveToFirst()) {
                String v = c.getString(0);
                if (v != null) return v;
            }
        } catch (Exception ignored) {
        }
        return "document.txt";
    }

    private byte[] readBounded(InputStream stream) throws Exception {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        byte[] chunk = new byte[8192];
        int n;
        while ((n = stream.read(chunk)) != -1) {
            if (out.size() + n > DocumentConverter.MAX_SOURCE_BYTES) {
                throw new IllegalArgumentException("File larger than 20 MB.");
            }
            out.write(chunk, 0, n);
        }
        return out.toByteArray();
    }

    @Override
    protected void onDestroy() {
        unregisterReceiver(installStatus);
        executor.shutdownNow();
        super.onDestroy();
    }
}
