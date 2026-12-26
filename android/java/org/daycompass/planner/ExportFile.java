package org.daycompass.planner;

import java.util.Base64;

/** Bound imported attachment data and document titles before opening Android's picker. */
final class ExportFile {
    private static final int LIMIT = 512 * 1024;

    static byte[] attachment(String value) {
        if (value.startsWith("data:")) {
            int comma = value.indexOf(',');
            if (comma < 0 || !value.substring(0, comma).endsWith(";base64"))
                throw new IllegalArgumentException();
            value = value.substring(comma + 1);
        }
        if (value.length() > 4 * ((LIMIT + 2) / 3)) throw new IllegalArgumentException();
        byte[] bytes = Base64.getDecoder().decode(value);
        if (bytes.length > LIMIT) throw new IllegalArgumentException();
        return bytes;
    }

    static String name(String filename) {
        if (filename == null) return "DayCompass.daycompass";
        // An imported name can exceed both Android IPC and filesystem limits.
        // Keep at most 255 UTF-8 bytes, retaining the extension for MIME lookup.
        if (filename.length() > 85) {
            int dot = filename.lastIndexOf('.');
            String suffix = dot > 0 && filename.length() - dot <= 16 ? filename.substring(dot) : "";
            filename = filename.substring(0, 85 - suffix.length()) + suffix;
        }
        String safe = filename.replaceAll("[^\\p{L}\\p{N}_. -]", "_").trim();
        return safe.isEmpty() || safe.equals(".") || safe.equals("..") ? "DayCompass.daycompass" : safe;
    }
}
