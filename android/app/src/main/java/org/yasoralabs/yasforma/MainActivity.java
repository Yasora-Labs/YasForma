package org.yasoralabs.yasforma;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.database.Cursor;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.BitmapDrawable;
import android.graphics.drawable.ColorDrawable;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.LayerDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.provider.OpenableColumns;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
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

    // Warm jasmine paper Glass UI tokens
    private static final int COLOR_BG = Color.rgb(238, 246, 246);
    private static final int COLOR_SURFACE = Color.argb(176, 255, 255, 255);
    private static final int COLOR_PREVIEW = Color.argb(176, 244, 250, 250);
    private static final int COLOR_BORDER = Color.rgb(205, 225, 226);
    private static final int COLOR_TEXT = Color.rgb(16, 33, 35);
    private static final int COLOR_SECONDARY = Color.rgb(67, 92, 95);
    private static final int COLOR_MUTED = Color.rgb(107, 130, 133);
    private static final int COLOR_GOLD = Color.rgb(184, 134, 45);

    private final ExecutorService executor = Executors.newSingleThreadExecutor();
    private TextView status;
    private TextView preview;
    private Button saveButton;
    private Button shareButton;
    private ProgressBar progress;
    private String markdown = "";
    private String filename = "document";

    @Override
    public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().setStatusBarColor(COLOR_BG);
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(20), dp(24), dp(20), dp(20));
        BitmapDrawable flower = (BitmapDrawable) getDrawable(R.drawable.yasforma_glass);
        flower.setGravity(Gravity.CENTER);
        root.setBackground(new LayerDrawable(new Drawable[] {new ColorDrawable(COLOR_BG), flower}));

        // Header row with flat jasmine icon
        LinearLayout headerRow = new LinearLayout(this);
        headerRow.setOrientation(LinearLayout.HORIZONTAL);
        headerRow.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout.LayoutParams headerParams = new LinearLayout.LayoutParams(-1, -2);
        headerParams.bottomMargin = dp(16);

        ImageView icon = new ImageView(this);
        icon.setImageResource(R.drawable.yasforma_icon);
        LinearLayout.LayoutParams iconParams = new LinearLayout.LayoutParams(dp(48), dp(48));
        iconParams.rightMargin = dp(12);
        headerRow.addView(icon, iconParams);

        LinearLayout titleCol = new LinearLayout(this);
        titleCol.setOrientation(LinearLayout.VERTICAL);
        TextView header = new TextView(this);
        header.setText("YasForma");
        header.setTextSize(20);
        header.setTypeface(Typeface.DEFAULT_BOLD);
        header.setTextColor(COLOR_TEXT);
        titleCol.addView(header);

        TextView description = new TextView(this);
        description.setText("Offline Android companion · Local conversion");
        description.setTextSize(13);
        description.setTextColor(COLOR_SECONDARY);
        titleCol.addView(description);
        headerRow.addView(titleCol, new LinearLayout.LayoutParams(0, -2, 1));
        root.addView(headerRow, headerParams);

        // Controls card
        LinearLayout card = new LinearLayout(this);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setPadding(dp(16), dp(16), dp(16), dp(16));
        card.setBackground(cardSurface(COLOR_SURFACE, COLOR_BORDER, 16));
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
        halfLeft.rightMargin = dp(8);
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
        root.addView(card, cardParams);

        progress = new ProgressBar(this);
        progress.setVisibility(View.GONE);
        root.addView(progress);

        LinearLayout statusRow = new LinearLayout(this);
        statusRow.setOrientation(LinearLayout.HORIZONTAL);
        statusRow.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout.LayoutParams statusRowParams = new LinearLayout.LayoutParams(-1, -2);
        statusRowParams.bottomMargin = dp(12);

        View dot = new View(this);
        GradientDrawable dotBg = new GradientDrawable();
        dotBg.setShape(GradientDrawable.OVAL);
        dotBg.setColor(COLOR_GOLD);
        dot.setBackground(dotBg);
        LinearLayout.LayoutParams dotParams = new LinearLayout.LayoutParams(dp(8), dp(8));
        dotParams.rightMargin = dp(8);
        statusRow.addView(dot, dotParams);

        status = new TextView(this);
        status.setText("Ready · TXT, MD, HTML, CSV, JSON, XML, DOCX, PPTX, XLSX");
        status.setTextSize(12);
        status.setTextColor(COLOR_MUTED);
        statusRow.addView(status, new LinearLayout.LayoutParams(0, -2, 1));
        root.addView(statusRow, statusRowParams);

        // Preview surface
        ScrollView scroll = new ScrollView(this);
        scroll.setBackground(cardSurface(COLOR_PREVIEW, COLOR_BORDER, 12));
        scroll.setPadding(dp(16), dp(12), dp(16), dp(12));
        preview = new TextView(this);
        preview.setTextSize(13);
        preview.setTypeface(Typeface.MONOSPACE);
        preview.setTextColor(COLOR_TEXT);
        preview.setTextIsSelectable(true);
        preview.setText("Choose a file to preview its Markdown. Original files stay unchanged.\n\nPDF and image OCR are not included in this offline Android companion.");
        scroll.addView(preview);
        root.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));

        setContentView(root);
        acceptShareIntent(getIntent());
    }

    private GradientDrawable cardSurface(int fill, int stroke, int radiusDp) {
        GradientDrawable d = new GradientDrawable();
        d.setColor(fill);
        d.setCornerRadius(dp(radiusDp));
        d.setStroke(dp(1), stroke);
        return d;
    }

    private Button styledButton(String label, boolean primary) {
        Button b = new Button(this);
        b.setText(label);
        b.setAllCaps(false);
        b.setTextSize(14);
        if (primary) {
            b.setTextColor(COLOR_BG);
            b.setBackground(cardSurface(COLOR_TEXT, COLOR_TEXT, 10));
        } else {
            b.setTextColor(COLOR_TEXT);
            b.setBackground(cardSurface(COLOR_SURFACE, COLOR_BORDER, 10));
        }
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

    private int dp(int x) {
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
        executor.shutdownNow();
        super.onDestroy();
    }
}
