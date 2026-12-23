package org.yasoralabs.yasforma;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertThrows;
import static org.junit.Assert.assertTrue;

import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.security.MessageDigest;
import org.junit.Test;

public class UpdateLogicTest {
    private static final String BASE = "https://github.com/" + UpdateLogic.REPO + "/releases/download/v0.5.0/";

    private static String release(String tag, boolean pre, boolean draft) {
        return "{\"tag_name\":\"" + tag + "\",\"prerelease\":" + pre + ",\"draft\":" + draft + ",\"body\":\"notes " + tag + "\",\"assets\":["
                + "{\"name\":\"a.apk\",\"url\":\"https://api.github.com/repos/" + UpdateLogic.REPO + "/releases/assets/1\",\"browser_download_url\":\"" + BASE + "a.apk\"},"
                + "{\"name\":\"evil.apk\",\"url\":\"https://evil.example/x\",\"browser_download_url\":\"https://evil.example/x\"}]}";
    }

    private static UpdateLogic.Http reply(int code, String body) {
        return (url, token, accept) -> new UpdateLogic.Response(code, body, null);
    }

    @Test public void versionCompare() {
        assertTrue(UpdateLogic.isNewer("0.5.0", "0.4.0-alpha"));
        assertTrue(UpdateLogic.isNewer("v0.4.0", "0.4.0-alpha"));
        assertTrue(UpdateLogic.isNewer("0.4.0-beta.2", "0.4.0-beta.1"));
        assertTrue(UpdateLogic.isNewer("0.10.0", "0.9.0"));
        assertFalse(UpdateLogic.isNewer("0.4.0-alpha", "0.4.0-alpha"));
        assertFalse(UpdateLogic.isNewer("0.3.9", "0.4.0"));
        assertFalse(UpdateLogic.isNewer("garbage", "0.4.0"));
    }

    @Test public void availableKeepsOnlyRepoAssets() {
        UpdateLogic.Result r = UpdateLogic.check(reply(200, release("v0.5.0", false, false)), null, false, "0.4.0-alpha");
        assertEquals(UpdateLogic.Status.AVAILABLE, r.status);
        assertEquals("0.5.0", r.version);
        assertEquals(1, r.assets.size());
        assertTrue(r.assets.containsKey("a.apk"));
    }

    @Test public void tokenSelectsApiUrlAndIsPassedOn() {
        String[] seen = new String[1];
        UpdateLogic.Http http = (url, token, accept) -> { seen[0] = token; return new UpdateLogic.Response(200, release("v0.5.0", false, false), null); };
        UpdateLogic.Result r = UpdateLogic.check(http, "ghp_x", false, "0.4.0");
        assertEquals("ghp_x", seen[0]);
        assertTrue(r.assets.get("a.apk").startsWith("https://api.github.com/repos/"));
    }

    @Test public void privateRepoAndBadToken() {
        UpdateLogic.Result r = UpdateLogic.check(reply(404, ""), null, false, "0.4.0");
        assertEquals(UpdateLogic.Status.PRIVATE, r.status);
        assertEquals("Updates unavailable: repository is private, add an access token in Settings", r.message());
        assertEquals(UpdateLogic.Status.BAD_TOKEN, UpdateLogic.check(reply(404, ""), "t", false, "0.4.0").status);
    }

    @Test public void publicRepoWithoutReleasesIsNotPrivate() {
        UpdateLogic.Http http = (url, token, accept) -> url.endsWith("/releases/latest") ? new UpdateLogic.Response(404, "", null) : new UpdateLogic.Response(200, "{}", null);
        assertEquals(UpdateLogic.Status.CURRENT, UpdateLogic.check(http, null, false, "0.4.0").status);
    }

    @Test public void offlineAndRateLimitAreSilent() {
        UpdateLogic.Http boom = (u, t, a) -> { throw new IOException("offline"); };
        assertEquals(UpdateLogic.Status.OFFLINE, UpdateLogic.check(boom, null, false, "0.4.0").status);
        UpdateLogic.Http limited = (u, t, a) -> new UpdateLogic.Response(403, "", "0");
        assertEquals(UpdateLogic.Status.OFFLINE, UpdateLogic.check(limited, null, false, "0.4.0").status);
        assertEquals(UpdateLogic.Status.OFFLINE, UpdateLogic.check(reply(200, "not json"), null, false, "0.4.0").status);
    }

    @Test public void betaChannelAndDrafts() {
        String list = "[" + release("v0.6.0-beta.1", true, false) + "," + release("v0.7.0", false, true) + "," + release("v0.5.0", false, false) + "]";
        assertEquals("0.6.0-beta.1", UpdateLogic.check(reply(200, list), null, true, "0.4.0").version);
        assertEquals(UpdateLogic.Status.CURRENT, UpdateLogic.check(reply(200, release("v9.0.0", true, false)), null, false, "0.4.0").status);
    }

    @Test public void rateLimit24hAndSkip() {
        assertTrue(UpdateLogic.shouldCheck(true, 0, 100_000_000L));
        assertFalse(UpdateLogic.shouldCheck(true, 100_000_000L - 3_600_000L, 100_000_000L));
        assertTrue(UpdateLogic.shouldCheck(true, 100_000_000L - 86_400_001L, 100_000_000L));
        assertFalse(UpdateLogic.shouldCheck(false, 0, 100_000_000L));
        UpdateLogic.Result r = new UpdateLogic.Result(UpdateLogic.Status.AVAILABLE, "0.5.0", "", null);
        assertFalse(UpdateLogic.worthProposing(r, "0.5.0", false));
        assertTrue(UpdateLogic.worthProposing(r, "0.5.0", true));
    }

    @Test public void urlAllowList() {
        assertTrue(UpdateLogic.allowedAssetUrl(BASE + "a.apk"));
        assertFalse(UpdateLogic.allowedAssetUrl("http://github.com/" + UpdateLogic.REPO + "/releases/download/v1/a.apk"));
        assertFalse(UpdateLogic.allowedAssetUrl("https://github.com/other/repo/releases/download/v1/a.apk"));
        assertFalse(UpdateLogic.allowedAssetUrl("https://evil.example/a.apk"));
        assertTrue(UpdateLogic.allowedRedirect("https://objects.githubusercontent.com/x"));
        assertFalse(UpdateLogic.allowedRedirect("http://objects.githubusercontent.com/x"));
    }

    @Test public void hashVerification() throws Exception {
        File f = File.createTempFile("upd", ".apk");
        Files.write(f.toPath(), "apk-bytes".getBytes(StandardCharsets.UTF_8));
        StringBuilder good = new StringBuilder();
        for (byte b : MessageDigest.getInstance("SHA-256").digest("apk-bytes".getBytes(StandardCharsets.UTF_8))) good.append(String.format("%02x", b));
        UpdateLogic.verify(f, good.toString());
        assertTrue(f.exists());
        assertThrows(IOException.class, () -> UpdateLogic.verify(f, "0".repeat(64)));
        assertFalse(f.exists());
        assertEquals(good.toString(), UpdateLogic.parseSums(good + "  dist/a.apk\nbad line").get("a.apk"));
        assertNull(UpdateLogic.parseSums("nothing").get("a.apk"));
    }
}
