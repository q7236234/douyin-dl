import java.lang.reflect.Method;
import java.nio.file.*;
import java.util.List;

/** JVM harness: calls MainActivity's private static TikTok parsers via reflection
 *  against REAL TikTok page/feed data saved from the VM probes. Test-only. */
public class TkTest {
    static int pass = 0, fail = 0;
    static Class<?> cls;

    static void check(String name, boolean ok, String detail) {
        if (ok) { pass++; System.out.println("PASS " + name + (detail == null ? "" : " — " + detail)); }
        else { fail++; System.out.println("FAIL " + name + (detail == null ? "" : " — " + detail)); }
    }

    static Object call(String name, Class<?>[] sig, Object... args) throws Exception {
        Method m = cls.getDeclaredMethod(name, sig);
        m.setAccessible(true);
        return m.invoke(null, args);
    }

    @SuppressWarnings("unchecked")
    static List<String> videoUrls(Object r) throws Exception {
        if (r == null) return null;
        java.lang.reflect.Field f = r.getClass().getDeclaredField("videoUrls");
        f.setAccessible(true);
        return (List<String>) f.get(r);
    }

    static String strField(Object r, String name) throws Exception {
        if (r == null) return null;
        java.lang.reflect.Field f = r.getClass().getDeclaredField(name);
        f.setAccessible(true);
        return (String) f.get(r);
    }

    public static void main(String[] args) throws Exception {
        cls = Class.forName("com.amani.douyindl.MainActivity");

        // --- URL helpers ---
        check("id canonical", "7106594312292453675".equals(call("extractTikTokId",
            new Class[]{String.class}, "https://www.tiktok.com/@tiktok/video/7106594312292453675")), null);
        check("id photo", "1234567890123456789".equals(call("extractTikTokId",
            new Class[]{String.class}, "https://www.tiktok.com/@u/photo/1234567890123456789")), null);
        check("id embed", "7106594312292453675".equals(call("extractTikTokId",
            new Class[]{String.class}, "https://www.tiktok.com/embed/v2/7106594312292453675")), null);
        check("id query", "7106594312292453675".equals(call("extractTikTokId",
            new Class[]{String.class}, "https://www.tiktok.com/?aweme_id=7106594312292453675")), null);
        check("id short-link none", call("extractTikTokId",
            new Class[]{String.class}, "https://vm.tiktok.com/ZMabc123/") == null, null);
        check("id douyin none", call("extractTikTokId",
            new Class[]{String.class}, "https://www.douyin.com/video/1234567890123456789") == null, null);
        check("author", "tiktok".equals(call("extractTikTokAuthor",
            new Class[]{String.class}, "https://www.tiktok.com/@tiktok/video/7106594312292453675")), null);
        check("kind photo", "photo".equals(call("extractTikTokKind",
            new Class[]{String.class}, "https://www.tiktok.com/@u/photo/123")), null);
        check("kind video", "video".equals(call("extractTikTokKind",
            new Class[]{String.class}, "https://www.tiktok.com/@u/video/123")), null);
        check("isTikTok vt", (Boolean) call("isTikTokUrl",
            new Class[]{String.class}, "https://vt.tiktok.com/ZMabc123/"), null);
        check("isTikTok douyin false", !((Boolean) call("isTikTokUrl",
            new Class[]{String.class}, "https://www.douyin.com/video/123")), null);
        check("supported tiktok", (Boolean) call("containsSupportedLink",
            new Class[]{String.class}, "see https://vm.tiktok.com/ZMabc123/"), null);

        // --- web page parse (real HTML, 411KB) ---
        String html = new String(Files.readAllBytes(Paths.get("/tmp/tk_page.html")), "UTF-8");
        Object r1 = call("parseTikTokWebHtml", new Class[]{String.class}, html);
        List<String> urls1 = videoUrls(r1);
        check("web result non-null", r1 != null, null);
        check("web videoUrls non-empty", urls1 != null && !urls1.isEmpty(),
            urls1 == null ? "null" : urls1.size() + " candidates");
        boolean allClean = true, anyTiktokCdn = false;
        if (urls1 != null) for (String u : urls1) {
            if (u.contains("download") || u.contains("watermark")) allClean = false;
            if (u.contains("tiktokcdn") || u.contains("tiktok.com/video")) anyTiktokCdn = true;
        }
        check("web candidates watermark-free", allClean, null);
        check("web candidates are tiktokcdn", anyTiktokCdn, urls1 == null ? null : urls1.get(0).substring(0, 70));
        check("web desc", strField(r1, "desc") != null && strField(r1, "desc").contains("frogs"),
            strField(r1, "desc"));
        check("web author", "tiktok".equals(strField(r1, "authorName")), strField(r1, "authorName"));
        check("web cover", strField(r1, "coverUrl") != null, strField(r1, "coverUrl"));

        // --- feed API parse (real JSON, 518KB) ---
        String feed = new String(Files.readAllBytes(Paths.get("/tmp/tk_feed.json")), "UTF-8");
        Object r2 = call("parseTikTokFeedJson", new Class[]{String.class, String.class}, feed, "7106594312292453675");
        List<String> urls2 = videoUrls(r2);
        check("feed result non-null", r2 != null, null);
        check("feed videoUrls non-empty", urls2 != null && !urls2.isEmpty(),
            urls2 == null ? "null" : urls2.size() + " candidates");
        boolean allClean2 = true;
        if (urls2 != null) for (String u : urls2) {
            if (u.contains("download") || u.contains("watermark")) allClean2 = false;
        }
        check("feed candidates watermark-free", allClean2, null);
        check("feed author", "tiktok".equals(strField(r2, "authorName")), strField(r2, "authorName"));
        check("feed desc", strField(r2, "desc") != null && strField(r2, "desc").contains("frogs"), null);

        // --- embed parse (synthetic minimal island) ---
        String embed = "<html><script id=\"__FRONTITY_CONNECT_STATE__\" type=\"application/json\">"
            + "{\"x\":{\"itemInfos\":{\"id\":\"7106594312292453675\",\"text\":\"hi\","
            + "\"covers\":[\"https://c.example/cover.jpg\"],"
            + "\"video\":{\"urls\":[\"https://v19e.tiktokcdn.com/abc/video.mp4\"],"
            + "\"videoMeta\":{\"width\":1080,\"height\":1920}}},"
            + "\"authorInfos\":{\"uniqueId\":\"someuser\"}}}</script></html>";
        // note: authorInfos is a SIBLING of itemInfos (ttdwn's layout), not nested inside it
        Object r3 = call("parseTikTokEmbedHtml", new Class[]{String.class}, embed);
        List<String> urls3 = videoUrls(r3);
        check("embed result non-null", r3 != null, null);
        check("embed video url", urls3 != null && urls3.size() == 1 && urls3.get(0).contains("tiktokcdn"),
            urls3 == null ? "null" : urls3.toString());
        check("embed author", "someuser".equals(strField(r3, "authorName")), strField(r3, "authorName"));

        System.out.println("==== " + pass + " passed, " + fail + " failed ====");
        if (fail > 0) System.exit(1);
    }
}
