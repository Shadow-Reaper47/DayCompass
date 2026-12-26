package org.daycompass.planner;

import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.Base64;

public final class ExportFileTest {
    private static void invalid(String value) {
        try {
            ExportFile.attachment(value);
            throw new AssertionError("Accepted invalid attachment");
        } catch (IllegalArgumentException expected) { }
    }

    public static void main(String[] args) {
        byte[] data = new byte[512 * 1024];
        data[data.length - 1] = (byte)0xff;
        String raw = Base64.getEncoder().encodeToString(data);
        if (!Arrays.equals(data, ExportFile.attachment(raw))) throw new AssertionError("Attachment data");
        if (!Arrays.equals(data, ExportFile.attachment("data:image/png;base64," + raw)))
            throw new AssertionError("Data URL");
        invalid(Base64.getEncoder().encodeToString(new byte[data.length + 1]));
        invalid("%%%");
        invalid("data:text/plain,abcd");
        if (!"journal.daycompass".equals(ExportFile.name("journal.daycompass")))
            throw new AssertionError("Backup name");
        String longName = ExportFile.name("../" + new String(new char[500]).replace('\0', '水') + ".pdf");
        if (longName.contains("/") || !longName.endsWith(".pdf")
            || longName.getBytes(StandardCharsets.UTF_8).length > 255)
            throw new AssertionError("Provider filename");
        System.out.println("Android export file tests passed");
    }
}
