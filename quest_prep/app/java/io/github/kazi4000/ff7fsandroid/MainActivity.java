package io.github.kazi4000.ff7fsandroid;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.res.ColorStateList;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Typeface;
import android.net.Uri;
import android.os.Bundle;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.os.Process;
import android.os.StatFs;
import android.provider.Settings;
import android.text.Editable;
import android.text.InputType;
import android.util.Log;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.SeekBar;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.io.FileOutputStream;
import java.io.FileInputStream;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;
import java.io.IOException;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.io.BufferedInputStream;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.NetworkInterface;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.Collections;
import java.util.Enumeration;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Iterator;
import java.util.List;
import java.util.Locale;
import java.util.zip.ZipFile;

import io.github.kazi4000.ff7fsandroid.Style.State;

/**
 * FF7FS Android Setup: builds the game for this device from the user's own files and installs it.
 *
 *  1. Permissions: all files access (read FF7FS/, write the game's OBB folder) and installing
 *     apps; the process restarts once after the second one (RestartActivity).
 *  2. FF7FS/ff7fs-1.0.28-dlc.zip: the XAPK of version 1.0.28 and the 35 DLC paks; or a NoxPlayer
 *     backup (.npbk, or its extracted .vmdk) of the user's install, read without making the zip.
 *  3. The game's signing key: kept in the app (files/keys/game.p12) with a copy in FF7FS/, or
 *     imported from a .p12 in FF7FS/ (e.g. the key of a game installed from a PC build). Android
 *     only updates an installed app with the key that signed it.
 *  4. Build (quest_prep/prep_pipeline.py in the embedded CPython), sign (apksig), install
 *     (PackageInstaller): an update keeps the installed 1.1 GB obbassets split.
 */
public final class MainActivity extends Activity implements PrepBridge.Listener {
    static final String TAG = "FF7FS_PREP";
    static final String EXTRA_RESTARTED = "restarted";
    static final File SDCARD = Environment.getExternalStorageDirectory();
    static final File DOCUMENTS_DIR = Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOCUMENTS);
    static final File FF7FS_DIR = new File(DOCUMENTS_DIR, "FF7FS");
    static final File LEGACY_FF7FS_DIR = new File(SDCARD, "FF7FS");
    static final File OBB_DIR = new File(SDCARD, "Android/obb/" + GameInstaller.GAME);
    static final String ZIP_NAME = "ff7fs-1.0.28-dlc.zip";
    static final String[] BACKUP_SUFFIXES = {".npbk", ".vmdk"};
    static final String XAPK_MEMBER = "ff7fs-1.0.28.xapk";
    static final String KEY_BACKUP = "ff7fs-game-key.p12";
    static final char[] KEY_PASSWORD = "android".toCharArray();
    static final long GB = 1L << 30;
    static final String[] STAGES = {"Game files", "Catalog and paks", "In-game server", "Game APK", "DLC and install"};
    private static final int MAX_LOG_CHARS = 60_000;

    /** A build is running (kept across activity instances of the same process). */
    private static volatile boolean busy;
    /** Result of the last build in this process: null (none), true or false. */
    private static volatile Boolean lastResult;

    private final Handler ui = new Handler(Looper.getMainLooper());
    private Style style;
    private static final int REQ_PICK_BACKUP = 4101, EXPECTED_DLC_PAKS = 35;
    private static final String SHADER_ARCHIVE = "ShaderArchive-Game-GLSL_ES3_1_ANDROID.ushaderbytecode";
    private Style.Step permStorageStep, permInstallStep, zipStep, xrayStep, keyStep, gameStep, spaceStep;
    private volatile boolean pickingFile;
    private volatile String xrayKey;
    private volatile XrayResult xrayResult;
    private Button buildBtn, backupNowBtn, revertBtn, openBtn, detailsBtn;
    static final File BACKUP_DIR = new File(FF7FS_DIR, "backup_prev");
    private TextView hintView, stageTitle, stageDetail, logView, mpStatusView;
    private Button mpSoloBtn, mpHostBtn, mpJoinBtn, updateBtn;
    private TextView updateStatusView;
    private TextView adsSensLabel;
    private SeekBar adsSensSeek;
    private String latestTag, latestApkUrl;
    private LinearLayout progressCard, logCard;
    private ProgressBar progressBar;
    private ScrollView logScroll;

    // The state shown by refresh()
    private File zip;
    private SigningKey key;
    private File keyToImport;
    private GameInstaller.Installed game;
    private boolean full, blocked;

    // ---------------------------------------------------------------- screen

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        style = new Style(this);
        getWindow().setStatusBarColor(Style.BG);
        getWindow().setNavigationBarColor(Style.BG);

        LinearLayout column = new LinearLayout(this);
        column.setOrientation(LinearLayout.VERTICAL);
        int widthPx = Math.min(getResources().getDisplayMetrics().widthPixels - style.dp(48), style.dp(760));
        ScrollView page = new ScrollView(this);
        page.setBackgroundColor(Style.BG);
        page.setFillViewport(true);
        FrameLayout center = new FrameLayout(this);
        center.setPadding(0, style.dp(28), 0, style.dp(28));
        center.addView(column, new FrameLayout.LayoutParams(widthPx, FrameLayout.LayoutParams.WRAP_CONTENT,
                Gravity.CENTER_HORIZONTAL));
        page.addView(center);

        column.addView(header());
        TextView intro = style.text(this, 14.5f, Style.MUTED, Typeface.DEFAULT);
        intro.setText("Builds the game for this device from your own v1.0.28 backup (" + ZIP_NAME
                + ", a .zip containing the XAPK + DLC, or a NoxPlayer .npbk backup in Download/ or Documents/FF7FS) and installs it offline.");
        column.addView(intro, style.spaced(14));

        LinearLayout steps = style.card(this);
        permStorageStep = addStep(steps, "Step 1 · All files access", false);
        permInstallStep = addStep(steps, "Step 2 · Install permission (restarts once)", true);
        zipStep = addStep(steps, "Step 3 · Game files", true);
        xrayStep = addStep(steps, "Archive X-Ray check", true);
        keyStep = addStep(steps, "Signing key", true);
        gameStep = addStep(steps, "Game on this device", true);
        spaceStep = addStep(steps, "Free space", true);
        column.addView(steps, style.spaced(20));

        buildBtn = style.button(this, "Build and install the game", true);
        buildBtn.setOnClickListener(v -> startBuild());
        column.addView(buildBtn, style.spaced(22));
        backupNowBtn = style.button(this, "Back up current game build", false);
        backupNowBtn.setVisibility(View.GONE);
        backupNowBtn.setOnClickListener(v -> startManualBackup());
        column.addView(backupNowBtn, style.spaced(10));
        revertBtn = style.button(this, "Revert to previous version", false);
        revertBtn.setVisibility(View.GONE);
        revertBtn.setOnClickListener(v -> confirmRevert());
        column.addView(revertBtn, style.spaced(10));
        hintView = style.text(this, 13, Style.MUTED, Typeface.DEFAULT);
        hintView.setGravity(Gravity.CENTER_HORIZONTAL);
        column.addView(hintView, style.spaced(8));

        progressCard = style.card(this);
        stageTitle = style.text(this, 15.5f, Style.TEXT, Style.MEDIUM);
        progressCard.addView(stageTitle);
        progressBar = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        progressBar.setProgressTintList(ColorStateList.valueOf(Style.ACCENT));
        progressBar.setProgressBackgroundTintList(ColorStateList.valueOf(Style.DISABLED));
        progressBar.setMax(STAGES.length * 100);
        progressCard.addView(progressBar, style.spaced(10));
        stageDetail = style.text(this, 13, Style.MUTED, Typeface.DEFAULT);
        progressCard.addView(stageDetail, style.spaced(6));
        progressCard.setVisibility(View.GONE);
        column.addView(progressCard, style.spaced(18));

        openBtn = style.button(this, "Open the game", false);
        openBtn.setOnClickListener(v -> {
            if (game != null && !blocked) {
                new Thread(() -> GameInstaller.backupCurrentInstall(this, BACKUP_DIR, true, this::log), "ff7fs-verify-backup").start();
            }
            Intent launch = getPackageManager().getLaunchIntentForPackage(GameInstaller.GAME);
            if (launch != null) startActivity(launch);
        });
        LinearLayout.LayoutParams openLp = style.spaced(14);
        openLp.width = LinearLayout.LayoutParams.WRAP_CONTENT;
        openLp.gravity = Gravity.CENTER_HORIZONTAL;
        column.addView(openBtn, openLp);

        LinearLayout mpCard = style.card(this);
        TextView mpTitle = style.text(this, 16, Style.TEXT, Style.BOLD);
        mpTitle.setText("Multiplayer Mode (Phone-to-Phone)");
        mpCard.addView(mpTitle);
        mpStatusView = style.text(this, 13, Style.MUTED, Typeface.DEFAULT);
        mpCard.addView(mpStatusView, style.spaced(6));

        LinearLayout mpRow = new LinearLayout(this);
        mpRow.setOrientation(LinearLayout.HORIZONTAL);
        mpSoloBtn = style.button(this, "Solo", false);
        mpHostBtn = style.button(this, "Host", false);
        mpJoinBtn = style.button(this, "Join", false);
        mpSoloBtn.setOnClickListener(v -> setMpSolo());
        mpHostBtn.setOnClickListener(v -> setMpHost());
        mpJoinBtn.setOnClickListener(v -> askMpJoin());
        LinearLayout.LayoutParams btnLp = new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f);
        btnLp.setMargins(style.dp(4), 0, style.dp(4), 0);
        mpRow.addView(mpSoloBtn, btnLp);
        mpRow.addView(mpHostBtn, btnLp);
        mpRow.addView(mpJoinBtn, btnLp);
        mpCard.addView(mpRow, style.spaced(12));
        column.addView(mpCard, style.spaced(18));

        LinearLayout saveCard = style.card(this);
        TextView saveTitle = style.text(this, 16, Style.TEXT, Style.BOLD);
        saveTitle.setText("Save Data Backup (Portable)");
        saveCard.addView(saveTitle);
        TextView saveHint = style.text(this, 12.5f, Style.MUTED, Typeface.DEFAULT);
        saveHint.setText("Exports or restores your profile, cosmetics, Chocobo Farm, settings & signing key in Documents/FF7FS/.");
        saveCard.addView(saveHint, style.spaced(6));
        LinearLayout saveRow = new LinearLayout(this);
        saveRow.setOrientation(LinearLayout.HORIZONTAL);
        Button exportSaveBtn = style.button(this, "Export Save Backup", false);
        Button restoreSaveBtn = style.button(this, "Restore Save Backup", false);
        exportSaveBtn.setOnClickListener(v -> exportPortableSave());
        restoreSaveBtn.setOnClickListener(v -> promptRestorePortableSave());
        LinearLayout.LayoutParams saveBtnLp = new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f);
        saveBtnLp.setMargins(style.dp(4), 0, style.dp(4), 0);
        saveRow.addView(exportSaveBtn, saveBtnLp);
        saveRow.addView(restoreSaveBtn, saveBtnLp);
        saveCard.addView(saveRow, style.spaced(12));
        column.addView(saveCard, style.spaced(18));

        LinearLayout sensCard = style.card(this);
        TextView sensTitle = style.text(this, 16, Style.TEXT, Style.BOLD);
        sensTitle.setText("Controls & Sensitivity");
        sensCard.addView(sensTitle);

        LinearLayout sensHeader = new LinearLayout(this);
        sensHeader.setOrientation(LinearLayout.HORIZONTAL);
        sensHeader.setGravity(Gravity.CENTER_VERTICAL);
        adsSensLabel = style.text(this, 13.5f, Style.MUTED, Typeface.DEFAULT);
        adsSensLabel.setLayoutParams(new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f));
        Button adsResetBtn = style.button(this, "Reset", false);
        adsResetBtn.setPadding(style.dp(12), style.dp(4), style.dp(12), style.dp(4));
        sensHeader.addView(adsSensLabel);
        sensHeader.addView(adsResetBtn);
        sensCard.addView(sensHeader, style.spaced(8));

        adsSensSeek = new SeekBar(this);
        adsSensSeek.setMax(55); // 0.25x .. 3.00x in 0.05x steps (25 = 1.50x)
        adsSensSeek.setProgressTintList(ColorStateList.valueOf(Style.ACCENT));
        adsSensSeek.setThumbTintList(ColorStateList.valueOf(Style.ACCENT));
        adsSensSeek.setProgressBackgroundTintList(ColorStateList.valueOf(Style.DISABLED));
        sensCard.addView(adsSensSeek, style.spaced(6));

        TextView sensHint = style.text(this, 12, Style.MUTED, Typeface.DEFAULT);
        sensHint.setText("Scales aim-down-sights & scope turn speed (saved to Documents/FF7FS/settings.ini; rebuild game once to apply).");
        sensCard.addView(sensHint, style.spaced(4));
        column.addView(sensCard, style.spaced(18));

        adsSensSeek.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override
            public void onProgressChanged(SeekBar bar, int progress, boolean fromUser) {
                float val = 0.25f + (progress * 0.05f);
                updateAdsSensLabel(val);
            }
            @Override public void onStartTrackingTouch(SeekBar bar) {}
            @Override
            public void onStopTrackingTouch(SeekBar bar) {
                float val = 0.25f + (bar.getProgress() * 0.05f);
                saveAdsSensitivity(val);
            }
        });
        adsResetBtn.setOnClickListener(v -> {
            adsSensSeek.setProgress(25);
            saveAdsSensitivity(1.50f);
        });
        loadAdsSensitivity();

        LinearLayout updCard = style.card(this);
        TextView updTitle = style.text(this, 16, Style.TEXT, Style.BOLD);
        updTitle.setText("App Updates (GitHub)");
        updCard.addView(updTitle);
        updateStatusView = style.text(this, 13, Style.MUTED, Typeface.DEFAULT);
        updateStatusView.setText("Current version: v" + versionName());
        updCard.addView(updateStatusView, style.spaced(6));
        updateBtn = style.button(this, "Check for updates", false);
        updateBtn.setOnClickListener(v -> onUpdateClicked());
        updCard.addView(updateBtn, style.spaced(10));
        Button kofiBtn = style.button(this, "Support on Ko-fi", false);
        kofiBtn.setOnClickListener(v -> startActivity(new Intent(Intent.ACTION_VIEW, android.net.Uri.parse("https://ko-fi.com/lewiskvincent95701"))));
        updCard.addView(kofiBtn, style.spaced(10));
        column.addView(updCard, style.spaced(18));

        detailsBtn = style.button(this, "Show details", false);
        detailsBtn.setBackground(null);
        detailsBtn.setTextColor(Style.MUTED);
        detailsBtn.setOnClickListener(v -> showDetails(logCard.getVisibility() != View.VISIBLE));
        LinearLayout.LayoutParams detailsLp = style.spaced(18);
        detailsLp.width = LinearLayout.LayoutParams.WRAP_CONTENT;
        detailsLp.gravity = Gravity.CENTER_HORIZONTAL;
        column.addView(detailsBtn, detailsLp);

        logCard = style.card(this);
        logView = style.text(this, 11, Style.MUTED, Typeface.MONOSPACE);
        logView.setTextIsSelectable(true);
        logView.setText("", TextView.BufferType.EDITABLE);
        logScroll = new ScrollView(this);
        logScroll.setNestedScrollingEnabled(true);
        logScroll.addView(logView);
        logCard.addView(logScroll, new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, style.dp(300)));
        logCard.setVisibility(View.GONE);
        column.addView(logCard, style.spaced(6));

        TextView footer = style.text(this, 12, Style.MUTED, Typeface.DEFAULT);
        footer.setGravity(Gravity.CENTER_HORIZONTAL);
        footer.setText("A community preservation project, free and open source (GPL-3.0). Not affiliated with "
                + "Square Enix. Uses your own copy of the game.");
        column.addView(footer, style.spaced(24));

        setContentView(page);
        PrepBridge.listener = this;
        log("FF7FS Android Setup " + versionName() + " on Android " + android.os.Build.VERSION.RELEASE);
        checkGithubUpdate(true);
    }

    /** The optional banner (assets/prep/banner.jpg, see build_prep_app.py), then the title. */
    private View header() {
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        Bitmap banner = null;
        try (java.io.InputStream in = getAssets().open("prep/banner.jpg")) {
            banner = BitmapFactory.decodeStream(in);
        } catch (IOException ignored) {
            // no banner in this build: the title row has the emblem
        }
        if (banner != null) {
            ImageView image = new ImageView(this);
            image.setImageBitmap(banner);
            image.setAdjustViewBounds(true);
            image.setScaleType(ImageView.ScaleType.FIT_CENTER);
            image.setBackground(style.rounded(android.graphics.Color.WHITE, 16, 0));
            image.setClipToOutline(true);
            box.addView(image, new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT,
                    LinearLayout.LayoutParams.WRAP_CONTENT));
        }
        LinearLayout row = new LinearLayout(this);
        row.setGravity(Gravity.CENTER_VERTICAL);
        if (banner == null) {
            TextView emblem = style.text(this, 26, Style.ACCENT, Style.BOLD);
            emblem.setText("◆");
            emblem.setGravity(Gravity.CENTER);
            emblem.setBackground(style.rounded(Style.CARD, 14, Style.ACCENT_DIM));
            row.addView(emblem, new LinearLayout.LayoutParams(style.dp(52), style.dp(52)));
        }
        LinearLayout texts = new LinearLayout(this);
        texts.setOrientation(LinearLayout.VERTICAL);
        texts.setPadding(banner == null ? style.dp(16) : 0, 0, 0, 0);
        TextView title = style.text(this, 26, Style.TEXT, Style.BOLD);
        title.setText("FF7FS Android Setup");
        TextView subtitle = style.text(this, 13, Style.ACCENT, Style.MEDIUM);
        subtitle.setText("FINAL FANTASY VII THE FIRST SOLDIER · Android");
        subtitle.setLetterSpacing(0.04f);
        texts.addView(title);
        texts.addView(subtitle);
        row.addView(texts);
        box.addView(row, style.spaced(banner == null ? 0 : 18));
        return box;
    }

    private Style.Step addStep(LinearLayout card, String name, boolean divider) {
        if (divider) card.addView(style.divider(this));
        Style.Step step = new Style.Step(style, this, name);
        card.addView(step.root);
        return step;
    }

    private void showDetails(boolean show) {
        logCard.setVisibility(show ? View.VISIBLE : View.GONE);
        detailsBtn.setText(show ? "Hide details" : "Show details");
        if (show) logScroll.post(() -> logScroll.fullScroll(View.FOCUS_DOWN));
    }

    @Override
    protected void onResume() {
        super.onResume();
        loadAdsSensitivity();
        refresh();
    }

    private String versionName() {
        try {
            return getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
        } catch (Exception e) {
            return "?";
        }
    }

    // ---------------------------------------------------------------- state

    private void refresh() {
        boolean storage = Environment.isExternalStorageManager();
        boolean installs = getPackageManager().canRequestPackageInstalls();
        boolean obb = storage && installs && obbWritable();
        if (storage && installs && !obb && !busy && !getIntent().getBooleanExtra(EXTRA_RESTARTED, false)) {
            log("Restarting to reach the game's OBB folder...");
            startActivity(new Intent(this, RestartActivity.class).putExtra(RestartActivity.EXTRA_PID, Process.myPid()));
            return;
        }

        // 1. Step 1: All files access
        if (!storage) {
            permStorageStep.set(State.TODO, "Grant All Files Access to read Documents/FF7FS and write OBB data.");
            permStorageStep.action("Allow", v -> startActivity(new Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION,
                    Uri.parse("package:" + getPackageName()))));
        } else {
            FF7FS_DIR.mkdirs();
            permStorageStep.set(State.OK, "All files access granted.");
            permStorageStep.action(null, null);
        }

        // 2. Step 2: Install permission (restarts once to mount Android/obb)
        if (!storage) {
            permInstallStep.set(State.WAIT, "Complete Step 1 first.");
            permInstallStep.action(null, null);
        } else if (!installs) {
            permInstallStep.set(State.TODO, "Allow installing apps (Setup restarts once to unlock Android/obb/).");
            permInstallStep.action("Allow", v -> startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                    Uri.parse("package:" + getPackageName()))));
        } else if (!obb) {
            permInstallStep.set(State.ERROR, "OBB folder is not writable yet. Close and reopen Setup.");
            permInstallStep.action(null, null);
        } else {
            permInstallStep.set(State.OK, "Install permission granted & OBB folder ready.");
            permInstallStep.action(null, null);
        }

        // 3. Step 3: Game files + manual picker + X-Ray gate
        zip = null;
        boolean xrayOk = false;
        if (!obb) {
            zipStep.set(State.WAIT, "Complete Steps 1 and 2 first.");
            zipStep.action(null, null);
            xrayStep.set(State.WAIT, "Waiting for permissions.");
        } else if (pickingFile) {
            zipStep.set(State.WAIT, "Copying selected backup into Documents/FF7FS/…");
            zipStep.action(null, null);
            xrayStep.set(State.WAIT, "Waiting for file copy.");
        } else {
            String[] problem = new String[1];
            zip = findZip(problem);
            zipStep.action(zip != null ? "Change" : "Pick file", v -> launchBackupPicker());
            if (zip != null) {
                zipStep.set(State.OK, (zip.getParentFile() != null && zip.getParentFile().equals(LEGACY_FF7FS_DIR) ? "FF7FS/" : "Documents/FF7FS/") + zip.getName() + " · "
                        + (isBackup(zip.getName()) ? "NoxPlayer backup · " : "") + gb(zip.length()));
                String sig = zip.getAbsolutePath() + ":" + zip.length() + ":" + zip.lastModified();
                XrayResult xr = xrayResult;
                if (xr != null && sig.equals(xrayKey)) {
                    xrayOk = xr.ok;
                    xrayStep.set(xr.ok ? State.OK : State.ERROR, xr.summary);
                } else {
                    xrayStep.set(State.WAIT, "Inspecting archive contents (X-Ray check)…");
                    startXrayCheck(zip, sig);
                }
            } else {
                xrayKey = null;
                xrayResult = null;
                zipStep.set(State.TODO, problem[0]);
                xrayStep.set(State.WAIT, "Select a valid v1.0.28 backup above.");
            }
        }

        // 3. Signing key
        key = null;
        keyToImport = null;
        boolean keyOk = false;
        if (!storage) {
            keyStep.set(State.WAIT, "Waiting for file access.");
        } else {
            try {
                String text = chooseKey();
                keyOk = keyToImport == null;
                keyStep.set(keyOk ? State.OK : State.TODO, text);
            } catch (Exception e) {
                keyStep.set(State.ERROR, e.getMessage());
            }
        }
        keyStep.action(keyToImport != null ? "Import" : null, v -> askKeyPassword());

        // 4. Game on this device
        blocked = false;
        full = true;
        try {
            game = GameInstaller.installed(this);
        } catch (Exception e) {
            game = null;
        }
        if (game == null) {
            gameStep.set(State.OK, "Not installed yet: it will be installed.");
        } else if (key == null && keyToImport == null) {
            blocked = true;
            gameStep.set(State.ERROR, "Installed and signed with a key this app does not have. Put that key (.p12) in "
                    + "Documents/FF7FS, or uninstall the game in your device's Settings (this deletes its data on this device).");
        } else if (key != null && !game.signedBy(key)) {
            blocked = true;
            gameStep.set(State.ERROR, "Installed and signed with another key (" + fingerprint(game.signer) + "). Put "
                    + "that key (.p12) in Documents/FF7FS, or uninstall the game in your device's Settings (this deletes its "
                    + "data on this device).");
        } else {
            full = !game.hasObbAssets;
            gameStep.set(State.OK, "Version " + game.versionName + " installed: "
                    + (full ? "it will be reinstalled." : "it will be updated (your data stays)."));
        }

        // 5. Free space
        long free = new StatFs(getFilesDir().getPath()).getAvailableBytes();
        long need = (full ? 5 : 3) * GB + (dlcCopied() ? 0 : 3 * GB);
        spaceStep.set(free >= need ? State.OK : State.TODO, gb(free) + " free · about " + gb(need) + " needed");

        boolean ready = storage && installs && obb && zip != null && xrayOk && keyOk && !blocked && !pickingFile;
        buildBtn.setEnabled(ready && !busy);
        buildBtn.setText(busy ? "Working…" : game != null && !blocked ? "Rebuild and update the game"
                : "Build and install the game");
        if (busy) hintView.setText("Keep the screen on. This takes a few minutes.");
        else if (Boolean.TRUE.equals(lastResult)) hintView.setText("Done. The game is installed and ready.");
        else if (Boolean.FALSE.equals(lastResult)) hintView.setText("The last build stopped. Show details to see why.");
        else if (ready) hintView.setText("Takes a few minutes. The first build also copies the DLC (about 3 GB).");
        else hintView.setText("Complete the steps above to continue.");
        openBtn.setVisibility(game != null && !busy && !blocked ? View.VISIBLE : View.GONE);
        boolean canBackup = !busy && storage && game != null && !blocked;
        backupNowBtn.setVisibility(canBackup ? View.VISIBLE : View.GONE);
        List<File> prevSplits = storage ? GameInstaller.listBackupSplits(BACKUP_DIR) : Collections.emptyList();
        boolean canRevert = !busy && !prevSplits.isEmpty() && installs && (game == null || !blocked);
        revertBtn.setVisibility(canRevert ? View.VISIBLE : View.GONE);
        if (canRevert) {
            String lbl = GameInstaller.readBackupLabel(BACKUP_DIR);
            revertBtn.setText(lbl != null ? "Revert to last working (" + lbl + ")" : "Revert to last working version");
        }
        refreshMp(storage);
    }


    private void startManualBackup() {
        if (busy || game == null || blocked) return;
        busy = true;
        lastResult = null;
        progressCard.setVisibility(View.VISIBLE);
        stageTitle.setText("Backing up current game build");
        stageDetail.setText("Saving APK splits to Documents/FF7FS/backup_prev");
        progressBar.setIndeterminate(true);
        refresh();
        new Thread(() -> {
            boolean ok = GameInstaller.backupCurrentInstall(this, BACKUP_DIR, true, this::log);
            ui.post(() -> {
                busy = false;
                progressBar.setIndeterminate(false);
                progressCard.setVisibility(View.GONE);
                refresh();
                hintView.setText(ok ? "Backup saved. You can now revert anytime." : "Backup failed. Show details to see why.");
            });
        }, "ff7fs-backup").start();
    }

    private void confirmRevert() {
        List<File> splits = GameInstaller.listBackupSplits(BACKUP_DIR);
        if (splits.isEmpty()) {
            refresh();
            return;
        }
        String lbl = GameInstaller.readBackupLabel(BACKUP_DIR);
        new AlertDialog.Builder(this)
                .setTitle("Revert game build?")
                .setMessage("Restores " + (lbl != null ? lbl : "the previous build")
                        + ". Your save data, OBB, and DLC paks stay intact.")
                .setNegativeButton("Cancel", null)
                .setPositiveButton("Revert", (d, w) -> startRevert(splits))
                .show();
    }

    private void startRevert(List<File> splits) {
        if (busy) return;
        busy = true;
        lastResult = null;
        progressCard.setVisibility(View.VISIBLE);
        stageTitle.setText("Reverting to previous build");
        stageDetail.setText("Confirm in the dialog if Android asks");
        progressBar.setIndeterminate(true);
        refresh();
        boolean inherit = game != null && game.hasObbAssets;
        new Thread(() -> {
            try {
                GameInstaller.install(this, splits, inherit, this::log,
                        intent -> ui.post(() -> startActivity(intent)),
                        ok -> ui.post(() -> {
                            busy = false;
                            lastResult = ok;
                            progressBar.setIndeterminate(false);
                            progressCard.setVisibility(View.GONE);
                            refresh();
                        }));
            } catch (Exception e) {
                log("Revert failed: " + e);
                ui.post(() -> {
                    busy = false;
                    lastResult = false;
                    progressBar.setIndeterminate(false);
                    progressCard.setVisibility(View.GONE);
                    refresh();
                });
            }
        }, "ff7fs-revert").start();
    }

    private static String gb(long bytes) {
        return String.format(Locale.US, "%.1f GB", bytes / (double) GB);
    }

    private static String fingerprint(java.security.cert.X509Certificate cert) {
        try {
            return "SHA-256 " + PrepBridge.sha256(cert.getEncoded()).substring(0, 16).toUpperCase(Locale.ROOT) + "…";
        } catch (Exception e) {
            return "unknown";
        }
    }

    private static boolean canWriteDir(File dir) {
        if (!dir.isDirectory() && !dir.mkdirs()) return false;
        File probe = new File(dir, ".ff7fs_probe");
        try (FileOutputStream out = new FileOutputStream(probe)) {
            out.write(1);
        } catch (IOException e) {
            return false;
        }
        return probe.delete();
    }

    private File stagedObbDir() {
        return new File(getFilesDir(), "staged_obb");
    }

    private boolean obbWritable() {
        if (canWriteDir(OBB_DIR)) return true;
        if (Environment.isExternalStorageManager() && canWriteDir(FF7FS_DIR)) return true;
        return Environment.isExternalStorageManager() && canWriteDir(stagedObbDir());
    }

    private static boolean dlcCopied() {
        String[] names = new File(OBB_DIR, "PersistentDownloadDir").list();
        return names != null && names.length >= 35;
    }

    static boolean isBackup(String name) {
        String lower = name.toLowerCase(Locale.ROOT);
        for (String suffix : BACKUP_SUFFIXES) if (lower.endsWith(suffix)) return true;
        return false;
    }

    private static void scanBackupDir(File dir, int depth, java.util.List<File> out) {
        if (depth > 3) return;
        File[] entries = dir.listFiles();
        if (entries == null) return;
        for (File f : entries) {
            if (f.isFile() && isBackup(f.getName())) {
                out.add(f);
            } else if (f.isDirectory() && !f.getName().startsWith(".")) {
                scanBackupDir(f, depth + 1, out);
            }
        }
    }

    private static java.util.List<File> collectBackupFiles(File dir) {
        java.util.List<File> out = new java.util.ArrayList<>();
        scanBackupDir(dir, 0, out);
        out.sort((a, b) -> {
            boolean aNpbk = a.getName().toLowerCase(Locale.ROOT).endsWith(".npbk");
            boolean bNpbk = b.getName().toLowerCase(Locale.ROOT).endsWith(".npbk");
            if (aNpbk != bNpbk) return aNpbk ? -1 : 1;
            return Long.compare(b.lastModified(), a.lastModified());
        });
        return out;
    }

    private static boolean zipContainsBackup(ZipFile z) {
        Enumeration<? extends java.util.zip.ZipEntry> entries = z.entries();
        while (entries.hasMoreElements()) {
            java.util.zip.ZipEntry entry = entries.nextElement();
            if (entry.isDirectory()) continue;
            String name = entry.getName();
            if (name.startsWith("__MACOSX/")) continue;
            if (isBackup(name)) return true;
        }
        return false;
    }

    private static boolean isValidGameZip(ZipFile z) {
        return zipContainsBackup(z) || zipContainsXapk(z);
    }

    /** The game files: a NoxPlayer backup (.npbk/.vmdk), FF7FS/ff7fs-1.0.28-dlc.zip, or another valid .zip (credit: yimmy). */
    private static File findZipInDir(File dir, String label, String[] problem) {
        if (!dir.isDirectory()) return null;
        java.util.List<File> backups = collectBackupFiles(dir);
        if (!backups.isEmpty()) {
            if (backups.size() == 1) return backups.get(0);
            problem[0] = "Several NoxPlayer backups in " + label + ": keep only the one with the game.";
            return null;
        }
        File named = new File(dir, ZIP_NAME);
        if (named.isFile()) return named;
        File[] zips = dir.listFiles((d, n) -> {
            String lower = n.toLowerCase(Locale.ROOT);
            return lower.endsWith(".zip") && !lower.startsWith("ff7fs-save-backup-");
        });
        if (zips == null || zips.length == 0) return null;
        java.util.List<File> validZips = new java.util.ArrayList<>();
        for (File zf : zips) {
            if (!zf.isFile()) continue;
            try (ZipFile z = new ZipFile(zf)) {
                if (isValidGameZip(z)) validZips.add(zf);
            } catch (IOException ignored) {
            }
        }
        if (validZips.size() == 1) return validZips.get(0);
        if (validZips.size() > 1) {
            problem[0] = "Several game .zip files in " + label + ": keep only " + ZIP_NAME + ".";
            return null;
        }
        if (zips.length > 1) {
            problem[0] = "Several .zip files in " + label + " (none contain v1.0.28 .xapk): place " + ZIP_NAME + " or a .npbk backup.";
            return null;
        }
        return zips[0];
    }

    private static boolean zipContainsXapk(ZipFile z) {
        if (z.getEntry(XAPK_MEMBER) != null) return true;
        Enumeration<? extends java.util.zip.ZipEntry> entries = z.entries();
        while (entries.hasMoreElements()) {
            java.util.zip.ZipEntry entry = entries.nextElement();
            if (entry.isDirectory()) continue;
            String name = entry.getName();
            if (name.startsWith("__MACOSX/")) continue;
            if (name.toLowerCase(Locale.ROOT).endsWith(".xapk")) return true;
        }
        return false;
    }

    private static File findValidZipInDownloads() {
        File dlDir = Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS);
        if (dlDir == null || !dlDir.isDirectory()) return null;
        java.util.List<File> dlBackups = collectBackupFiles(dlDir);
        if (!dlBackups.isEmpty()) return dlBackups.get(0);
        File[] files = dlDir.listFiles();
        if (files == null) return null;
        java.util.Arrays.sort(files, (a, b) -> {
            String la = a.getName().toLowerCase(Locale.ROOT);
            String lb = b.getName().toLowerCase(Locale.ROOT);
            int pa = la.endsWith(".npbk") ? 0 : la.endsWith(".vmdk") ? 1 : la.equals(ZIP_NAME) ? 2 : 3;
            int pb = lb.endsWith(".npbk") ? 0 : lb.endsWith(".vmdk") ? 1 : lb.equals(ZIP_NAME) ? 2 : 3;
            if (pa != pb) return Integer.compare(pa, pb);
            return Long.compare(b.lastModified(), a.lastModified());
        });
        for (File f : files) {
            if (!f.isFile()) continue;
            String lower = f.getName().toLowerCase(Locale.ROOT);
            if (isBackup(lower)) return f;
            if (lower.endsWith(".zip") && (lower.equals(ZIP_NAME) || ((lower.contains("ff7fs") || lower.contains("nox")) && f.length() > 500_000_000L))) {
                try (ZipFile z = new ZipFile(f)) {
                    if (isValidGameZip(z)) return f;
                } catch (IOException ignored) {
                }
            }
        }
        return null;
    }

    private static File findZip(String[] problem) {
        File candidate = findZipInDir(FF7FS_DIR, "Documents/FF7FS", problem);
        if (candidate == null && LEGACY_FF7FS_DIR.isDirectory()) {
            String[] p2 = new String[1];
            candidate = findZipInDir(LEGACY_FF7FS_DIR, "FF7FS", p2);
            if (candidate != null) problem[0] = null;
            else if (problem[0] == null) problem[0] = p2[0];
        }
        if (candidate == null) {
            File dlCandidate = findValidZipInDownloads();
            if (dlCandidate != null) { candidate = dlCandidate; problem[0] = null; }
        }
        if (candidate == null) {
            if (problem[0] == null) {
                problem[0] = "Place " + ZIP_NAME + " (or a NoxPlayer .npbk backup) in Download/ or Documents/FF7FS "
                        + "— no PC extraction needed.";
            }
            return null;
        }
        // A NoxPlayer backup (.npbk/.vmdk) is a 7z archive, not a zip: do not validate it with
        // ZipFile here. It is read later by the Python pipeline (from_backup / NoxBackup), which
        // will report any problem during the build. Only a plain .zip needs the XAPK check.
        if (!isBackup(candidate.getName())) {
            try (ZipFile z = new ZipFile(candidate)) {
                if (!isValidGameZip(z)) {
                    problem[0] = candidate.getName() + " does not contain a v1.0.28 .xapk file.";
                    return null;
                }
            } catch (IOException e) {
                problem[0] = candidate.getName() + " cannot be read: " + e.getMessage();
                return null;
            }
        }
        return candidate;
    }

    private File appKeyFile() {
        return new File(getFilesDir(), "keys/game.p12");
    }

    /** Sets key or keyToImport; returns the step's text. */
    private String chooseKey() throws Exception {
        File appKey = appKeyFile();
        if (appKey.isFile()) {
            key = SigningKey.load(appKey, KEY_PASSWORD);
            return fingerprint(key.certificate);
        }
        File backup = new File(FF7FS_DIR, KEY_BACKUP);
        File[] p12s = backup.isFile() ? new File[] {backup}
                : FF7FS_DIR.listFiles((d, n) -> n.toLowerCase(Locale.ROOT).endsWith(".p12"));
        if (p12s == null || p12s.length == 0) {
            return "A new key will be created, with a copy in Documents/FF7FS/" + KEY_BACKUP + ".";
        }
        if (p12s.length > 1) throw new Exception("Several .p12 files in Documents/FF7FS: keep only the game's key.");
        try {
            importKey(p12s[0], KEY_PASSWORD);
            return "Imported from Documents/FF7FS/" + p12s[0].getName() + " · " + fingerprint(key.certificate);
        } catch (Exception e) {
            keyToImport = p12s[0];
            return "Documents/FF7FS/" + p12s[0].getName() + " is protected by a password.";
        }
    }

    private void importKey(File p12, char[] password) throws Exception {
        SigningKey k = SigningKey.load(p12, password);
        k.save(appKeyFile(), KEY_PASSWORD);
        key = k;
        log("Key imported from " + p12 + ": " + fingerprint(k.certificate));
    }

    private void askKeyPassword() {
        File p12 = keyToImport;
        if (p12 == null) return;
        EditText input = new EditText(this);
        input.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        new AlertDialog.Builder(this)
                .setTitle("Password of " + p12.getName())
                .setView(input)
                .setPositiveButton("Import", (d, w) -> {
                    try {
                        importKey(p12, input.getText().toString().toCharArray());
                    } catch (Exception e) {
                        log("Could not open " + p12.getName() + ": " + e.getMessage());
                    }
                    refresh();
                })
                .setNegativeButton("Cancel", null)
                .show();
    }

    // ---------------------------------------------------------------- multiplayer

    private static boolean isNewerVersion(String remoteTag, String localVer) {
        String r = remoteTag.replaceFirst("^[vV]", "");
        String l = localVer.replaceFirst("^[vV]", "");
        String[] rp = r.split("[^0-9]+");
        String[] lp = l.split("[^0-9]+");
        for (int i = 0; i < Math.max(rp.length, lp.length); i++) {
            int rv = (i < rp.length && !rp[i].isEmpty()) ? Integer.parseInt(rp[i]) : 0;
            int lv = (i < lp.length && !lp[i].isEmpty()) ? Integer.parseInt(lp[i]) : 0;
            if (rv != lv) return rv > lv;
        }
        return false;
    }

    private void onUpdateClicked() {
        if (latestApkUrl != null && latestTag != null) downloadAndInstallUpdate();
        else checkGithubUpdate(false);
    }

    private void checkGithubUpdate(boolean silent) {
        if (!silent) {
            updateBtn.setEnabled(false);
            updateStatusView.setText("Checking GitHub for updates...");
        }
        new Thread(() -> {
            try {
                HttpURLConnection conn = (HttpURLConnection) new URL("https://api.github.com/repos/KazI4000/ff7fs-android/releases/latest").openConnection();
                conn.setRequestProperty("Accept", "application/vnd.github+json");
                conn.setRequestProperty("User-Agent", "FF7FS-Android-Setup");
                conn.setConnectTimeout(8000);
                conn.setReadTimeout(8000);
                if (conn.getResponseCode() != 200) throw new IOException("HTTP " + conn.getResponseCode());
                ByteArrayOutputStream baos = new ByteArrayOutputStream();
                try (InputStream in = new BufferedInputStream(conn.getInputStream())) {
                    byte[] buf = new byte[4096];
                    int n;
                    while ((n = in.read(buf)) > 0) baos.write(buf, 0, n);
                }
                JSONObject rel = new JSONObject(baos.toString("UTF-8"));
                String tag = rel.optString("tag_name", "");
                String apkUrl = null;
                JSONArray assets = rel.optJSONArray("assets");
                if (assets != null) {
                    for (int i = 0; i < assets.length(); i++) {
                        JSONObject a = assets.getJSONObject(i);
                        if (a.optString("name", "").endsWith(".apk")) {
                            apkUrl = a.optString("browser_download_url", null);
                            break;
                        }
                    }
                }
                final String fTag = tag, fUrl = apkUrl;
                ui.post(() -> {
                    updateBtn.setEnabled(true);
                    if (fUrl != null && isNewerVersion(fTag, versionName())) {
                        latestTag = fTag;
                        latestApkUrl = fUrl;
                        updateStatusView.setText("Update available: " + fTag + " (installed: v" + versionName() + ")");
                        updateBtn.setText("Download & install " + fTag);
                    } else {
                        latestTag = null;
                        latestApkUrl = null;
                        updateStatusView.setText("Up to date (v" + versionName() + ")");
                        updateBtn.setText("Check for updates");
                    }
                });
            } catch (Exception e) {
                ui.post(() -> {
                    updateBtn.setEnabled(true);
                    if (!silent) updateStatusView.setText("Update check failed: " + e.getMessage());
                });
            }
        }).start();
    }

    private void downloadAndInstallUpdate() {
        final String url = latestApkUrl, tag = latestTag;
        if (url == null) return;
        updateBtn.setEnabled(false);
        updateStatusView.setText("Downloading " + tag + "...");
        new Thread(() -> {
            try {
                File outApk = new File(getCacheDir(), "ff7fs-android-setup-update.apk");
                HttpURLConnection conn = (HttpURLConnection) new URL(url).openConnection();
                conn.setInstanceFollowRedirects(true);
                conn.setRequestProperty("User-Agent", "FF7FS-Android-Setup");
                conn.setConnectTimeout(15000);
                conn.setReadTimeout(30000);
                try (InputStream in = new BufferedInputStream(conn.getInputStream());
                     FileOutputStream out = new FileOutputStream(outApk)) {
                    byte[] buf = new byte[16384];
                    int n;
                    while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
                }
                ui.post(() -> updateStatusView.setText("Installing " + tag + "..."));
                GameInstaller.installSelf(this, outApk, this::log,
                        intent -> ui.post(() -> startActivity(intent)),
                        ok -> ui.post(() -> {
                            updateBtn.setEnabled(true);
                            updateStatusView.setText(ok ? "Updated to " + tag : "Update cancelled or failed.");
                        }));
            } catch (Exception e) {
                ui.post(() -> {
                    updateBtn.setEnabled(true);
                    updateStatusView.setText("Download failed: " + e.getMessage());
                });
            }
        }).start();
    }

    private static File mpHostFlag() {
        return new File(FF7FS_DIR, "mp_host.flag");
    }

    private static File mpClientJson() {
        return new File(FF7FS_DIR, "mp_client.json");
    }

    private void refreshMp(boolean storage) {
        if (mpStatusView == null) return;
        mpSoloBtn.setEnabled(storage && !busy);
        mpHostBtn.setEnabled(storage && !busy);
        mpJoinBtn.setEnabled(storage && !busy);
        if (!storage) {
            mpStatusView.setText("Allow file access above to configure Solo, Host, or Join.");
            return;
        }
        File client = mpClientJson();
        File host = mpHostFlag();
        if (client.isFile()) {
            String url = "(custom server)";
            try {
                JSONObject obj = new JSONObject(new String(Files.readAllBytes(client.toPath()), StandardCharsets.UTF_8));
                url = obj.optString("server_url", url);
            } catch (Exception ignored) {}
            mpStatusView.setText("Active: JOINING " + url + "\nLaunch the game to connect. (Requires v1.1.0+ game build)");
        } else if (host.isFile()) {
            String ips = detectLocalIps();
            mpStatusView.setText("Active: HOSTING on port 18080\nShare with friends: " + ips + "\nLaunch the game first so your server is running.");
        } else {
            mpStatusView.setText("Active: OFFLINE SOLO (127.0.0.1:18080)\nTap Host to let other phones join you, or Join to connect to a host.");
        }
    }

    private static String detectLocalIps() {
        List<String> urls = new ArrayList<>();
        try {
            for (NetworkInterface ni : Collections.list(NetworkInterface.getNetworkInterfaces())) {
                if (!ni.isUp() || ni.isLoopback()) continue;
                for (InetAddress addr : Collections.list(ni.getInetAddresses())) {
                    if (addr instanceof Inet4Address && !addr.isLoopbackAddress()) {
                        urls.add("http://" + addr.getHostAddress() + ":18080");
                    }
                }
            }
        } catch (Exception ignored) {}
        return urls.isEmpty() ? "http://<your-ip>:18080" : String.join(" or ", urls);
    }

    private void setMpSolo() {
        FF7FS_DIR.mkdirs();
        mpHostFlag().delete();
        mpClientJson().delete();
        log("Multiplayer mode: Offline Solo");
        refresh();
    }

    private void setMpHost() {
        FF7FS_DIR.mkdirs();
        mpClientJson().delete();
        try (FileOutputStream out = new FileOutputStream(mpHostFlag())) {
            out.write("1\n".getBytes(StandardCharsets.UTF_8));
        } catch (IOException e) {
            log("Failed to enable host mode: " + e.getMessage());
        }
        log("Multiplayer mode: Hosting on 0.0.0.0:18080 (" + detectLocalIps() + ")");
        refresh();
    }

    private void askMpJoin() {
        FF7FS_DIR.mkdirs();
        String prevUrl = "http://";
        String prevPass = "";
        String prevUser = "";
        try {
            if (mpClientJson().isFile()) {
                JSONObject prev = new JSONObject(new String(Files.readAllBytes(mpClientJson().toPath()), StandardCharsets.UTF_8));
                prevUrl = prev.optString("server_url", prevUrl);
                prevPass = prev.optString("server_password", "");
                prevUser = prev.optString("account_name", "");
            }
        } catch (Exception ignored) {}

        LinearLayout form = new LinearLayout(this);
        form.setOrientation(LinearLayout.VERTICAL);
        int pad = style.dp(18);
        form.setPadding(pad, style.dp(8), pad, 0);

        EditText urlInput = new EditText(this);
        urlInput.setHint("Host URL (e.g. http://145.241.240.124:18080)");
        urlInput.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
        urlInput.setText(prevUrl);

        TextView statusLine = style.text(this, 13f, Style.MUTED, Style.MEDIUM);
        statusLine.setText("● Enter a server URL or tap Oracle Public Relay");
        LinearLayout.LayoutParams statusLp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        statusLp.topMargin = style.dp(6);
        statusLp.bottomMargin = style.dp(8);

        final int[] probeGen = new int[] { 0 };
        Runnable probeServer = () -> {
            String rawUrl = urlInput.getText().toString().trim();
            if (rawUrl.isEmpty() || rawUrl.equals("http://") || rawUrl.equals("https://")) {
                statusLine.setTextColor(Style.MUTED);
                statusLine.setText("● Enter a server URL or tap Oracle Public Relay");
                return;
            }
            final String base = (!rawUrl.startsWith("http://") && !rawUrl.startsWith("https://"))
                    ? ("http://" + rawUrl) : rawUrl;
            final String cleanBase = base.endsWith("/") ? base.substring(0, base.length() - 1) : base;
            final int gen = ++probeGen[0];
            statusLine.setTextColor(Style.WARN);
            statusLine.setText("● Checking " + cleanBase + " ...");
            new Thread(() -> {
                long t0 = android.os.SystemClock.elapsedRealtime();
                HttpURLConnection conn = null;
                try {
                    java.net.URL u = new java.net.URL(cleanBase + "/ff7fs/status");
                    conn = (HttpURLConnection) u.openConnection();
                    conn.setConnectTimeout(3500);
                    conn.setReadTimeout(3500);
                    conn.setRequestMethod("GET");
                    int code = conn.getResponseCode();
                    long ms = android.os.SystemClock.elapsedRealtime() - t0;
                    if (code >= 200 && code < 300) {
                        ByteArrayOutputStream bos = new ByteArrayOutputStream();
                        try (InputStream is = new BufferedInputStream(conn.getInputStream())) {
                            byte[] buf = new byte[512];
                            int r;
                            while ((r = is.read(buf)) != -1) bos.write(buf, 0, r);
                        }
                        JSONObject js = new JSONObject(bos.toString("UTF-8"));
                        int online = js.optInt("players_online", 0);
                        int matches = js.optInt("active_matches", 0);
                        String ver = js.optString("version", "");
                        String appVer = getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
                        boolean outdated = !ver.isEmpty() && appVer != null && !ver.equals(appVer) && ver.compareTo(appVer) < 0;
                        String verTag = ver.isEmpty() ? "" : (" · v" + ver + (outdated ? " (outdated < v" + appVer + ")" : ""));
                        runOnUiThread(() -> {
                            if (probeGen[0] != gen) return;
                            statusLine.setTextColor(outdated ? Style.WARN : Style.ACCENT);
                            statusLine.setText((outdated ? "▲ Outdated Relay (" : "● Online (") + ms + " ms · " + online + " online, " + matches + " match" + (matches == 1 ? "" : "es") + verTag + ")");
                        });
                    } else {
                        runOnUiThread(() -> {
                            if (probeGen[0] != gen) return;
                            statusLine.setTextColor(Style.ERROR);
                            statusLine.setText("● Server responded HTTP " + code);
                        });
                    }
                } catch (Exception e) {
                    runOnUiThread(() -> {
                        if (probeGen[0] != gen) return;
                        statusLine.setTextColor(Style.ERROR);
                        statusLine.setText("● Unreachable (" + e.getClass().getSimpleName() + ")");
                    });
                } finally {
                    if (conn != null) conn.disconnect();
                }
            }).start();
        };

        Button oraclePresetBtn = style.button(this, "Use Oracle Public Relay (145.241.240.124:18080)", false);
        oraclePresetBtn.setOnClickListener(v -> {
            urlInput.setText("http" + "://145.241.240.124:18080");
            urlInput.setSelection(urlInput.getText().length());
            probeServer.run();
        });
        LinearLayout.LayoutParams presetLp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        presetLp.bottomMargin = style.dp(8);

        Button testBtn = style.button(this, "Test Server Connection", false);
        testBtn.setOnClickListener(v -> probeServer.run());
        LinearLayout.LayoutParams testLp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        testLp.bottomMargin = style.dp(8);

        form.addView(oraclePresetBtn, presetLp);
        form.addView(urlInput);
        form.addView(statusLine, statusLp);
        form.addView(testBtn, testLp);
        if (prevUrl != null && prevUrl.length() > 8) {
            probeServer.run();
        }

        EditText userInput = new EditText(this);
        userInput.setHint("Player / Account Name (optional)");
        userInput.setInputType(InputType.TYPE_CLASS_TEXT);
        userInput.setText(prevUser);
        form.addView(userInput);

        EditText passInput = new EditText(this);
        passInput.setHint("Server Password (optional)");
        passInput.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        passInput.setText(prevPass);
        form.addView(passInput);

        new AlertDialog.Builder(this)
                .setTitle("Join Multiplayer Server")
                .setView(form)
                .setPositiveButton("Save", (d, w) -> {
                    String u = urlInput.getText().toString().trim();
                    if (u.isEmpty()) return;
                    if (!u.startsWith("http://") && !u.startsWith("https://")) u = "http://" + u;
                    try {
                        mpHostFlag().delete();
                        JSONObject cfg = new JSONObject();
                        cfg.put("server_url", u);
                        cfg.put("server_password", passInput.getText().toString().trim());
                        cfg.put("account_name", userInput.getText().toString().trim());
                        cfg.put("account_password", "");
                        try (FileOutputStream out = new FileOutputStream(mpClientJson())) {
                            out.write(cfg.toString(2).getBytes(StandardCharsets.UTF_8));
                        }
                        log("Multiplayer mode: Joining " + u);
                    } catch (Exception e) {
                        log("Failed to save mp_client.json: " + e.getMessage());
                    }
                    refresh();
                })
                .setNegativeButton("Cancel", null)
                .show();
    }

    // ---------------------------------------------------------------- build and install

    private void startBuild() {
        if (busy) return;
        busy = true;
        lastResult = null;
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        progressCard.setVisibility(View.VISIBLE);
        progressBar.setProgress(0);
        progress(0, STAGES.length, "Starting");
        refresh();
        File zipFile = zip;
        boolean fullInstall = full;
        new Thread(null, () -> {
            boolean started = false;
            try {
                started = buildAndInstall(zipFile, fullInstall);
            } catch (Throwable t) {
                log("ERROR: " + t);
                Log.e(TAG, "build failed", t);
            }
            if (!started) finished(false);
        }, "ff7fs-prep", 8L << 20).start();  // the stack size CPython expects of a main thread
    }

    /** Returns true when the install session was committed (finished() comes from its callback). */
    private boolean buildAndInstall(File zipFile, boolean fullInstall) throws Exception {
        SigningKey signingKey = key;
        if (signingKey == null) {
            signingKey = SigningKey.generate(appKeyFile(), KEY_PASSWORD);
            File backup = new File(FF7FS_DIR, KEY_BACKUP);
            signingKey.save(backup, KEY_PASSWORD);
            log("New signing key " + fingerprint(signingKey.certificate) + ", copy in " + backup + ". Keep a copy of "
                    + "it: updating the game needs this key.");
        }
        File obbTarget = canWriteDir(OBB_DIR) ? OBB_DIR : stagedObbDir();
        if (!obbTarget.isDirectory() && !obbTarget.mkdirs()) throw new IOException("mkdir " + obbTarget);
        File effectiveZip = zipFile;
        try (FileInputStream probe = new FileInputStream(zipFile)) {
            if (probe.read() < 0) throw new IOException("empty archive");
        } catch (IOException e) {
            effectiveZip = new File(getCacheDir(), zipFile.getName());
            log("Staging archive into app cache for Fire OS / scoped storage compatibility...");
            try (InputStream in = getContentResolver().openInputStream(Uri.fromFile(zipFile));
                 FileOutputStream out = new FileOutputStream(effectiveZip)) {
                if (in == null) throw new IOException("Cannot read " + zipFile);
                byte[] buf = new byte[1024 * 1024];
                int n;
                while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
            }
        }
        List<String> args = new ArrayList<>(Arrays.asList("--apk", getApplicationInfo().sourceDir, "--zip",
                effectiveZip.getPath(), "--obb", obbTarget.getPath()));
        if (fullInstall) args.add("--full");
        File preview = getExternalFilesDir("season-art");  // readable over USB, for checking the art
        if (preview != null) args.add("--preview-dir=" + preview.getPath());
        File settings = new File(FF7FS_DIR, "settings.ini");
        if (settings.isFile()) args.add("--settings=" + settings.getPath());
        long t0 = System.nanoTime();
        int code = PrepBridge.run(this, "quest_prep/prep_pipeline.py", args.toArray(new String[0]));
        if (code != 0) {
            log("The build failed (exit code " + code + ").");
            return false;
        }
        File prep = PrepBridge.prepDir(this);
        JSONObject report = new JSONObject(PrepBridge.readText(new File(prep, "repo/build/prep/report.json")));
        JSONObject splits = report.getJSONObject("splits");
        File apks = new File(prep, "repo/build/prep/apks");
        File signedDir = new File(getCacheDir(), "signed");
        PrepBridge.deleteTree(signedDir);
        if (!signedDir.isDirectory() && !signedDir.mkdirs()) throw new IOException("mkdir " + signedDir);
        List<File> signed = new ArrayList<>();
        for (Iterator<String> it = splits.keys(); it.hasNext(); ) {
            String name = it.next();
            File unsigned = new File(apks, splits.getJSONObject(name).getString("file"));
            File out = new File(signedDir, name);
            progress(4, STAGES.length, "Signing " + name);
            GameInstaller.sign(signingKey, unsigned, out);
            //noinspection ResultOfMethodCallIgnored
            unsigned.delete();
            signed.add(out);
        }
        log(String.format(Locale.US, "Built and signed in %.0f s", (System.nanoTime() - t0) / 1e9));
        if (game != null && !blocked) {
            progress(4, STAGES.length, "Backing up current game build for rollback");
            GameInstaller.backupCurrentInstall(this, BACKUP_DIR, false, this::log);
        }
        progress(4, STAGES.length, "Installing: confirm in the dialog if Android asks");
        File stagedObb = stagedObbDir();
        GameInstaller.install(this, signed, !fullInstall, this::log, intent -> ui.post(() -> startActivity(intent)),
                ok -> {
                    PrepBridge.deleteTree(signedDir);
                    if (ok && stagedObb.isDirectory()) {
                        try {
                            moveTree(stagedObb, OBB_DIR);
                            PrepBridge.deleteTree(stagedObb);
                        } catch (IOException e) {
                            log("Warning: failed to move staged OBB files: " + e.getMessage());
                        }
                    }
                    if (ok && countReadableObbPaks() < EXPECTED_DLC_PAKS) {
                        log("ERROR: Only " + countReadableObbPaks() + "/35 readable .pak files in " + OBB_DIR);
                        ok = false;
                    }
                    finished(ok);
                });
        return true;
    }

    private static void moveTree(File srcDir, File dstDir) throws IOException {
        if (!dstDir.isDirectory() && !dstDir.mkdirs()) throw new IOException("mkdir " + dstDir);
        File[] children = srcDir.listFiles();
        if (children == null) return;
        for (File child : children) {
            File target = new File(dstDir, child.getName());
            if (child.isDirectory()) {
                moveTree(child, target);
                //noinspection ResultOfMethodCallIgnored
                child.delete();
            } else {
                if (target.exists()) //noinspection ResultOfMethodCallIgnored
                    target.delete();
                if (!child.renameTo(target)) {
                    try (java.io.InputStream in = new java.io.FileInputStream(child);
                         java.io.OutputStream out = new java.io.FileOutputStream(target)) {
                        byte[] buf = new byte[1024 * 1024];
                        int n;
                        while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
                    }
                    //noinspection ResultOfMethodCallIgnored
                    child.delete();
                }
            }
        }
    }

    private void finished(boolean ok) {
        // The unwrapped XAPK (1.3 GB) is rebuilt from the zip or the backup when needed.
        PrepBridge.deleteTree(new File(PrepBridge.prepDir(this), "repo/build/cache"));
        busy = false;
        lastResult = ok;
        ui.post(() -> {
            getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            stageTitle.setText(ok ? "✓  The game is installed" : "✕  The build stopped");
            stageTitle.setTextColor(ok ? Style.ACCENT : Style.ERROR);
            stageDetail.setText(ok ? "Open it from here or from your app drawer." : "Show details for the log.");
            progressBar.setProgress(ok ? progressBar.getMax() : progressBar.getProgress());
            if (!ok) showDetails(true);
            refresh();
        });
    }

    // ---------------------------------------------------------------- PrepBridge.Listener

    @Override
    public void log(String line) {
        Log.i(TAG, line);
        ui.post(() -> {
            Editable text = logView.getEditableText();
            text.append(line).append('\n');
            if (text.length() > MAX_LOG_CHARS) text.delete(0, text.length() - MAX_LOG_CHARS);
            if (logCard.getVisibility() == View.VISIBLE) logScroll.post(() -> logScroll.fullScroll(View.FOCUS_DOWN));
        });
    }

    /** stage: 0-based, of the pipeline's stages (prep_pipeline.STAGES); the last one also covers install. */
    @Override
    public void progress(int stage, int stages, String text) {
        ui.post(() -> {
            int s = Math.min(stage, STAGES.length - 1);
            stageTitle.setTextColor(Style.TEXT);
            stageTitle.setText("Step " + (s + 1) + " of " + STAGES.length + " · " + STAGES[s]);
            stageDetail.setText(text);
            progressBar.setProgress(Math.max(progressBar.getProgress(), s * 100 + 50));
        });
    }

    @Override
    public void error(String traceback) {
        Log.e(TAG, traceback);
        ui.post(() -> showDetails(true));
    }
    private void updateAdsSensLabel(float val) {
        if (adsSensLabel != null) {
            adsSensLabel.setText(String.format(Locale.US, "ADS Sensitivity: %.2fx", val));
        }
    }

    private File activeSettingsFile() {
        File primary = new File(FF7FS_DIR, "settings.ini");
        if (primary.isFile()) return primary;
        File legacy = new File(LEGACY_FF7FS_DIR, "settings.ini");
        if (legacy.isFile()) return legacy;
        return primary;
    }

    private void loadAdsSensitivity() {
        float val = 1.50f;
        try {
            File f = activeSettingsFile();
            if (f.isFile()) {
                String content = new String(Files.readAllBytes(f.toPath()), StandardCharsets.UTF_8);
                for (String line : content.split("\\r?\\n")) {
                    String t = line.trim();
                    if (t.startsWith("ads_sensitivity")) {
                        int eq = t.indexOf('=');
                        if (eq > 0) {
                            String raw = t.substring(eq + 1).replaceAll("\\s+[#;].*$", "").trim();
                            val = Float.parseFloat(raw);
                            break;
                        }
                    }
                }
            }
        } catch (Exception ignored) {
        }
        val = Math.max(0.25f, Math.min(3.00f, val));
        int prog = Math.round((val - 0.25f) / 0.05f);
        if (adsSensSeek != null) adsSensSeek.setProgress(prog);
        updateAdsSensLabel(0.25f + prog * 0.05f);
    }

    private void saveAdsSensitivity(float val) {
        val = Math.max(0.25f, Math.min(3.00f, val));
        updateAdsSensLabel(val);
        if (!Environment.isExternalStorageManager()) {
            log("Grant file access first to save ADS sensitivity to Documents/FF7FS/settings.ini.");
            return;
        }
        try {
            FF7FS_DIR.mkdirs();
            File target = new File(FF7FS_DIR, "settings.ini");
            String content = "";
            if (target.isFile()) {
                content = new String(Files.readAllBytes(target.toPath()), StandardCharsets.UTF_8);
            } else {
                try (InputStream in = getAssets().open("prep/settings.ini")) {
                    ByteArrayOutputStream bos = new ByteArrayOutputStream();
                    byte[] buf = new byte[4096];
                    int n;
                    while ((n = in.read(buf)) > 0) bos.write(buf, 0, n);
                    content = bos.toString("UTF-8");
                } catch (IOException ignored) {
                    content = "[Controls]\nmouse_sensitivity = 1.0\ncamera_sensitivity = 1.0\nads_sensitivity = 1.50\ninvert_y = false\n";
                }
            }
            String formatted = String.format(Locale.US, "ads_sensitivity = %.2f", val);
            java.util.regex.Pattern adsPat = java.util.regex.Pattern.compile(
                    "^[ \\t]*ads_sensitivity[ \\t]*=[^\\r\\n]*", java.util.regex.Pattern.MULTILINE);
            java.util.regex.Pattern ctrlPat = java.util.regex.Pattern.compile(
                    "^([ \\t]*\\[Controls\\][ \\t]*)\\r?$", java.util.regex.Pattern.MULTILINE);
            if (adsPat.matcher(content).find()) {
                content = adsPat.matcher(content).replaceFirst(
                        java.util.regex.Matcher.quoteReplacement(formatted));
            } else if (ctrlPat.matcher(content).find()) {
                content = ctrlPat.matcher(content).replaceFirst(
                        "$1\n" + java.util.regex.Matcher.quoteReplacement(formatted));
            } else {
                content = content + (content.endsWith("\n") || content.isEmpty() ? "" : "\n")
                        + "[Controls]\n" + formatted + "\n";
            }
            try (FileOutputStream out = new FileOutputStream(target)) {
                out.write(content.getBytes(StandardCharsets.UTF_8));
            }
            log(String.format(Locale.US, "Saved %s to %s", formatted, target.getPath()));
        } catch (Exception e) {
            log("Failed to save ADS sensitivity: " + e.getMessage());
        }
    }

    private void exportPortableSave() {
        if (!android.os.Environment.isExternalStorageManager()) { android.widget.Toast.makeText(this, "Grant file access first.", android.widget.Toast.LENGTH_SHORT).show(); return; }
        FF7FS_DIR.mkdirs();
        File userDir = new File(FF7FS_DIR, "userdata");
        File settingsFile = new File(FF7FS_DIR, "settings.ini");
        File keyFile = new File(FF7FS_DIR, KEY_BACKUP);
        if (!userDir.isDirectory() && !settingsFile.isFile() && !keyFile.isFile()) {
            android.widget.Toast.makeText(this, "No save data found yet. Launch the game once first.", android.widget.Toast.LENGTH_SHORT).show();
            return;
        }
        String ts = new java.text.SimpleDateFormat("yyyyMMdd-HHmmss", Locale.US).format(new java.util.Date());
        File outZip = new File(FF7FS_DIR, "ff7fs-save-backup-" + ts + ".zip");
        File latestZip = new File(FF7FS_DIR, "ff7fs-save-backup-latest.zip");
        new Thread(() -> {
            try {
                try (java.util.zip.ZipOutputStream zos = new java.util.zip.ZipOutputStream(new FileOutputStream(outZip))) {
                    int count = 0;
                    if (userDir.isDirectory()) count += zipDirEntries(zos, userDir, "userdata/");
                    if (settingsFile.isFile()) { zipSingleFile(zos, settingsFile, "settings.ini"); count++; }
                    if (keyFile.isFile()) { zipSingleFile(zos, keyFile, KEY_BACKUP); count++; }
                    if (count == 0) throw new IOException("Nothing to back up yet.");
                }
                java.nio.file.Files.copy(outZip.toPath(), latestZip.toPath(), java.nio.file.StandardCopyOption.REPLACE_EXISTING);
                log("Exported portable save backup to " + outZip.getPath());
                runOnUiThread(() -> new android.app.AlertDialog.Builder(this)
                        .setTitle("Save Backup Exported")
                        .setMessage("Saved to:\nDocuments/FF7FS/" + outZip.getName() + "\n\nKeep this ZIP safe to transfer your progress to another device.")
                        .setPositiveButton("OK", null).show());
            } catch (Exception e) {
                log("Save export failed: " + e.getMessage());
                runOnUiThread(() -> android.widget.Toast.makeText(this, "Save export failed: " + e.getMessage(), android.widget.Toast.LENGTH_SHORT).show());
            }
        }, "ff7fs-save-export").start();
    }

    private static int zipDirEntries(java.util.zip.ZipOutputStream zos, File dir, String prefix) throws IOException {
        File[] files = dir.listFiles();
        if (files == null) return 0;
        int n = 0;
        for (File f : files) {
            if (f.getName().startsWith(".") || f.getName().endsWith(".tmp")) continue;
            if (f.isDirectory()) n += zipDirEntries(zos, f, prefix + f.getName() + "/");
            else if (f.isFile()) { zipSingleFile(zos, f, prefix + f.getName()); n++; }
        }
        return n;
    }

    private static void zipSingleFile(java.util.zip.ZipOutputStream zos, File file, String entryName) throws IOException {
        zos.putNextEntry(new java.util.zip.ZipEntry(entryName));
        try (java.io.FileInputStream fis = new java.io.FileInputStream(file)) {
            byte[] buf = new byte[8192];
            int r;
            while ((r = fis.read(buf)) > 0) zos.write(buf, 0, r);
        }
        zos.closeEntry();
    }

    private void promptRestorePortableSave() {
        if (!android.os.Environment.isExternalStorageManager()) { android.widget.Toast.makeText(this, "Grant file access first.", android.widget.Toast.LENGTH_SHORT).show(); return; }
        java.util.List<File> backups = new java.util.ArrayList<>();
        for (File dir : new File[]{FF7FS_DIR, new File(SDCARD, "Download")}) {
            File[] list = dir.isDirectory() ? dir.listFiles((d, n) ->
                    n.toLowerCase(Locale.ROOT).startsWith("ff7fs-save-backup-") && n.toLowerCase(Locale.ROOT).endsWith(".zip")) : null;
            if (list != null) java.util.Collections.addAll(backups, list);
        }
        if (backups.isEmpty()) { android.widget.Toast.makeText(this, "No ff7fs-save-backup-*.zip found in Documents/FF7FS/ or Download/.", android.widget.Toast.LENGTH_SHORT).show(); return; }
        java.util.Collections.sort(backups, (a, b) -> Long.compare(b.lastModified(), a.lastModified()));
        String[] labels = new String[backups.size()];
        for (int i = 0; i < backups.size(); i++) labels[i] = backups.get(i).getParentFile().getName() + "/" + backups.get(i).getName();
        new android.app.AlertDialog.Builder(this)
                .setTitle("Restore Save Backup")
                .setItems(labels, (d, which) -> restorePortableSave(backups.get(which)))
                .setNegativeButton("Cancel", null).show();
    }

    private void restorePortableSave(File zipFile) {
        new Thread(() -> {
            try {
                FF7FS_DIR.mkdirs();
                File userDir = new File(FF7FS_DIR, "userdata");
                userDir.mkdirs();
                int restored = 0;
                try (java.util.zip.ZipInputStream zis = new java.util.zip.ZipInputStream(new java.io.FileInputStream(zipFile))) {
                    java.util.zip.ZipEntry ze;
                    byte[] buf = new byte[8192];
                    while ((ze = zis.getNextEntry()) != null) {
                        if (ze.isDirectory()) continue;
                        String name = ze.getName().replace('\\', '/');
                        if (name.contains("..")) continue;
                        File out = (name.startsWith("userdata/") || name.equals("settings.ini") || name.equals(KEY_BACKUP))
                                ? new File(FF7FS_DIR, name) : null;
                        if (out == null) continue;
                        if (out.getParentFile() != null) out.getParentFile().mkdirs();
                        try (FileOutputStream fos = new FileOutputStream(out)) {
                            int r;
                            while ((r = zis.read(buf)) > 0) fos.write(buf, 0, r);
                        }
                        restored++;
                    }
                }
                if (restored == 0) throw new IOException("No valid save files found in ZIP.");
                try (FileOutputStream flag = new FileOutputStream(new File(userDir, ".restore_pending"))) { flag.write('1'); }
                final int restoredCount = restored;
                log("Restored " + restoredCount + " save file(s) from " + zipFile.getName());
                runOnUiThread(() -> {
                    loadAdsSensitivity();
                    refresh();
                    new android.app.AlertDialog.Builder(this)
                            .setTitle("Save Backup Restored")
                            .setMessage("Restored " + restoredCount + " file(s) from " + zipFile.getName() + ".\n\nClose the game if running, then tap Open the game to load your restored save.")
                            .setPositiveButton("OK", null).show();
                });
            } catch (Exception e) {
                log("Save restore failed: " + e.getMessage());
                runOnUiThread(() -> android.widget.Toast.makeText(this, "Save restore failed: " + e.getMessage(), android.widget.Toast.LENGTH_SHORT).show());
            }
        }, "ff7fs-save-restore").start();
    }

    private static final class XrayResult {
        final boolean ok;
        final String summary;
        XrayResult(boolean ok, String summary) { this.ok = ok; this.summary = summary; }
    }

    private void launchBackupPicker() {
        if (busy || pickingFile) return;
        Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        intent.addCategory(Intent.CATEGORY_OPENABLE);
        intent.setType("*/*");
        startActivityForResult(intent, REQ_PICK_BACKUP);
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode != REQ_PICK_BACKUP || resultCode != RESULT_OK || data == null || data.getData() == null) return;
        final Uri uri = data.getData();
        pickingFile = true; xrayKey = null; xrayResult = null; refresh();
        new Thread(() -> {
            try {
                String name = resolveDisplayName(uri);
                String lower = name.toLowerCase(Locale.ROOT);
                if (!lower.endsWith(".zip") && !lower.endsWith(".npbk") && !lower.endsWith(".vmdk")
                        && !lower.endsWith(".xapk") && !lower.endsWith(".apkm"))
                    throw new IOException("Unsupported file (" + name + "). Pick .zip, .npbk, .vmdk, .xapk, or .apkm.");
                FF7FS_DIR.mkdirs();
                File dst = new File(FF7FS_DIR, name), tmp = new File(FF7FS_DIR, name + ".part");
                long total = 0, lastUi = 0;
                try (InputStream in = getContentResolver().openInputStream(uri);
                     FileOutputStream out = new FileOutputStream(tmp)) {
                    if (in == null) throw new IOException("Could not open selected file.");
                    byte[] buf = new byte[1024 * 1024];
                    int n;
                    while ((n = in.read(buf)) > 0) {
                        out.write(buf, 0, n); total += n;
                        long now = android.os.SystemClock.elapsedRealtime();
                        if (now - lastUi > 400) { lastUi = now; final long c = total;
                            ui.post(() -> zipStep.set(State.WAIT, "Copying " + name + " (" + gb(c) + ")…")); }
                    }
                }
                if (dst.exists()) dst.delete();
                if (!tmp.renameTo(dst)) throw new IOException("Failed to save " + dst.getName());
                log("Imported backup via picker: " + dst.getPath() + " (" + gb(total) + ")");
            } catch (Exception e) {
                log("File picker failed: " + e.getMessage());
                ui.post(() -> android.widget.Toast.makeText(this, e.getMessage(), android.widget.Toast.LENGTH_LONG).show());
            } finally { pickingFile = false; ui.post(this::refresh); }
        }, "ff7fs-pick-backup").start();
    }

    private String resolveDisplayName(Uri uri) {
        try (android.database.Cursor c = getContentResolver().query(uri,
                new String[]{android.provider.OpenableColumns.DISPLAY_NAME}, null, null, null)) {
            if (c != null && c.moveToFirst() && c.getString(0) != null) return new File(c.getString(0).trim()).getName();
        } catch (Exception ignored) {}
        String seg = uri.getLastPathSegment();
        return (seg != null && !seg.isEmpty()) ? new File(seg).getName() : ZIP_NAME;
    }

    private void startXrayCheck(File candidate, String sig) {
        new Thread(() -> {
            XrayResult res = runXrayInspection(candidate);
            xrayKey = sig; xrayResult = res;
            ui.post(this::refresh);
        }, "ff7fs-xray").start();
    }

    private static XrayResult runXrayInspection(File candidate) {
        boolean hasXapk = false, hasShader = false;
        int dlcPaks = 0;
        String lower = candidate.getName().toLowerCase(Locale.ROOT);
        try {
            if (isBackup(lower)) {
                try (java.io.RandomAccessFile raf = new java.io.RandomAccessFile(candidate, "r")) {
                    byte[] h = new byte[6];
                    if (raf.read(h) == 6 && ((h[0] == 0x37 && h[1] == 0x7A && (h[2] & 0xFF) == 0xBC && (h[3] & 0xFF) == 0xAF)
                            || (h[0] == 'K' && h[1] == 'D' && h[2] == 'M' && h[3] == 'V'))) {
                        hasXapk = true; dlcPaks = EXPECTED_DLC_PAKS; hasShader = true;
                    }
                }
            } else {
                try (ZipFile z = new ZipFile(candidate)) {
                    java.util.zip.ZipEntry xapkEntry = null;
                    boolean hasBase = false, hasArm = false, hasObb = false;
                    Enumeration<? extends java.util.zip.ZipEntry> entries = z.entries();
                    while (entries.hasMoreElements()) {
                        java.util.zip.ZipEntry ze = entries.nextElement();
                        if (ze.isDirectory()) continue;
                        String name = ze.getName().replace('\\', '/');
                        String b = name.substring(name.lastIndexOf('/') + 1).toLowerCase(Locale.ROOT);
                        if (b.equals(XAPK_MEMBER) || b.endsWith(".xapk") || b.endsWith(".apkm")) { if (xapkEntry == null) xapkEntry = ze; }
                        else if (b.equals("com.square_enix.android_googleplay.ff7fsww.apk") || b.equals("base.apk")) hasBase = true;
                        else if (b.contains("arm64_v8a") && b.endsWith(".apk")) hasArm = true;
                        else if (b.contains("obbassets") && b.endsWith(".apk")) hasObb = true;
                        else if (name.contains("PersistentDownloadDir/") && b.endsWith(".pak") && ze.getSize() > 0) dlcPaks++;
                        else if (b.equals(SHADER_ARCHIVE.toLowerCase(Locale.ROOT)) && ze.getSize() > 0) hasShader = true;
                    }
                    if (xapkEntry != null) {
                        hasXapk = true;
                        if (!hasShader) {
                            try (java.util.zip.ZipInputStream in = new java.util.zip.ZipInputStream(new BufferedInputStream(z.getInputStream(xapkEntry)))) {
                                java.util.zip.ZipEntry ie;
                                while ((ie = in.getNextEntry()) != null) {
                                    String iname = ie.getName().toLowerCase(Locale.ROOT);
                                    if (iname.endsWith(SHADER_ARCHIVE.toLowerCase(Locale.ROOT))
                                            || (iname.contains("obbassets") && iname.endsWith(".apk"))) {
                                        hasShader = true;
                                        break;
                                    }
                                }
                            }
                        }
                    } else if (hasBase && hasArm && hasObb) { hasXapk = true; hasShader = true; }
                }
            }
        } catch (Exception e) { return new XrayResult(false, "✕ Could not read archive: " + e.getMessage()); }
        boolean ok = hasXapk && dlcPaks >= EXPECTED_DLC_PAKS && hasShader;
        String out = (hasXapk ? "✓ v1.0.28 base XAPK found\n" : "✕ Missing v1.0.28 base XAPK\n")
                + (dlcPaks >= EXPECTED_DLC_PAKS ? "✓ All 35 DLC .pak files present in PersistentDownloadDir/\n"
                    : "✕ Found " + dlcPaks + "/35 DLC .pak files in PersistentDownloadDir/\n")
                + (hasShader ? "✓ obbassets.apk & GLSL ES 3.1 shader pak intact" : "✕ Missing obbassets.apk / GLSL ES 3.1 shader pak");
        if (!ok) out += !hasXapk ? "\nYour archive is missing the v1.0.28 base XAPK."
                : dlcPaks < EXPECTED_DLC_PAKS ? "\nYour backup only has " + dlcPaks + "/35 DLC files—use a complete v1.0.28 + DLC backup."
                : "\nYour XAPK is missing the Android GLSL shader archive.";
        return new XrayResult(ok, out);
    }

    private int countReadableObbPaks() {
        int loose = 0;
        if (OBB_DIR.isDirectory()) {
            File[] paks = OBB_DIR.listFiles((d, n) -> n.toLowerCase(Locale.ROOT).endsWith(".pak")
                    && new File(d, n).isFile() && new File(d, n).canRead() && new File(d, n).length() > 0);
            if (paks != null) loose = paks.length;
        }
        if (loose >= EXPECTED_DLC_PAKS) return loose;
        try {
            android.content.pm.ApplicationInfo ai = getPackageManager().getApplicationInfo(GameInstaller.GAME, 0);
            if (ai.splitPublicSourceDirs != null) {
                int splitPaks = 0;
                for (String splitPath : ai.splitPublicSourceDirs) {
                    if (splitPath == null) continue;
                    File sf = new File(splitPath);
                    if (!sf.isFile()) continue;
                    try (ZipInputStream zis = new ZipInputStream(new BufferedInputStream(new FileInputStream(sf)))) {
                        ZipEntry e;
                        while ((e = zis.getNextEntry()) != null) {
                            String en = e.getName().toLowerCase(Locale.ROOT);
                            if (!e.isDirectory() && en.startsWith("assets/persistentdownloaddir/") && en.endsWith(".pak")) splitPaks++;
                        }
                    }
                }
                if (splitPaks > loose) return splitPaks;
            }
        } catch (Exception ignored) {}
        return loose;
    }
}
