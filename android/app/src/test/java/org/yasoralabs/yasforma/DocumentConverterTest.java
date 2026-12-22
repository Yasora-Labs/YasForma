package org.yasoralabs.yasforma;
import org.junit.Test;
import static org.junit.Assert.*;
public final class DocumentConverterTest {
    @Test public void navSwitchesByWidth(){
        assertTrue(NavLayout.atBottom(NavLayout.BREAKPOINT_DP-1));
        assertFalse(NavLayout.atBottom(NavLayout.BREAKPOINT_DP));
    }
    @Test public void csvMakesMarkdownTable(){
        String md=DocumentConverter.csvToMarkdown("Name,Score\n\"A,B\",5\n");
        assertTrue(md.contains("| Name | Score |"));
        assertTrue(md.contains("| A,B | 5 |"));
    }
    @Test public void htmlConvertsHeading(){
        assertTrue(DocumentConverter.htmlToMarkdown("<h1>Hello</h1><p>World</p>").contains("# Hello"));
    }
    @Test public void pdfIsClearlyUnsupported() throws Exception {
        try {DocumentConverter.convert("file.pdf",new byte[0]);fail("expected exception");}
        catch(UnsupportedOperationException e){
            String msg = e.getMessage();
            assertTrue(msg.contains("YasForma desktop app"));
            assertFalse(msg.contains("Windows"));
            assertFalse(msg.contains("MVP"));
        }
    }
    private static byte[] docx(String documentXml) throws Exception {
        java.io.ByteArrayOutputStream out = new java.io.ByteArrayOutputStream();
        try (java.util.zip.ZipOutputStream z = new java.util.zip.ZipOutputStream(out)) {
            z.putNextEntry(new java.util.zip.ZipEntry("word/document.xml"));
            z.write(documentXml.getBytes("UTF-8"));
            z.closeEntry();
        }
        return out.toByteArray();
    }
    private static final String W = "xmlns:w=\"http://schemas.openxmlformats.org/wordprocessingml/2006/main\"";
    @Test public void docxParagraphIsExtracted() throws Exception {
        String xml = "<w:document " + W + "><w:body><w:p><w:r><w:t>Hello docx</w:t></w:r></w:p></w:body></w:document>";
        assertTrue(DocumentConverter.convert("a.docx", docx(xml)).contains("Hello docx"));
    }
    @Test public void xmlWithDoctypeIsRejected() throws Exception {
        String xml = "<!DOCTYPE x [<!ENTITY e SYSTEM \"file:///etc/passwd\">]><w:document " + W + "><w:body><w:p><w:r><w:t>&e;</w:t></w:r></w:p></w:body></w:document>";
        try { DocumentConverter.convert("a.docx", docx(xml)); fail("expected exception"); }
        catch (Exception e) { assertTrue(e.getMessage().contains("DOCTYPE")); }
    }
    @Test public void utf16XmlIsRejected() throws Exception {
        String xml = "<!DOCTYPE x [<!ENTITY e \"v\">]><w:document " + W + "><w:body/></w:document>";
        java.io.ByteArrayOutputStream out = new java.io.ByteArrayOutputStream();
        try (java.util.zip.ZipOutputStream z = new java.util.zip.ZipOutputStream(out)) {
            z.putNextEntry(new java.util.zip.ZipEntry("word/document.xml"));
            z.write(xml.getBytes("UTF-16LE"));
            z.closeEntry();
        }
        try { DocumentConverter.convert("a.docx", out.toByteArray()); fail("expected exception"); }
        catch (Exception e) { assertTrue(e.getMessage().contains("UTF-8")); }
    }
    @Test public void lowercaseDoctypeIsRejected() throws Exception {
        String xml = "<!doctype x [<!entity e \"v\">]><w:document " + W + "><w:body/></w:document>";
        try { DocumentConverter.convert("a.docx", docx(xml)); fail("expected exception"); }
        catch (Exception e) { assertTrue(e.getMessage().contains("DOCTYPE")); }
    }
    @Test public void nonZipPptxAndXlsxAreRejected() throws Exception {
        byte[] garbage = "not a zip".getBytes("UTF-8");
        try { DocumentConverter.convert("bad.pptx", garbage); fail("expected exception"); }
        catch (IllegalArgumentException e) { assertTrue(e.getMessage().contains("ZIP")); }
        try { DocumentConverter.convert("bad.xlsx", garbage); fail("expected exception"); }
        catch (IllegalArgumentException e) { assertTrue(e.getMessage().contains("ZIP")); }
    }
    @Test public void cumulativeZipBombIsRejected() throws Exception {
        java.io.ByteArrayOutputStream out = new java.io.ByteArrayOutputStream();
        byte[] chunk = new byte[7 * 1024 * 1024];
        java.util.Arrays.fill(chunk, (byte) ' ');
        try (java.util.zip.ZipOutputStream z = new java.util.zip.ZipOutputStream(out)) {
            for (int i = 1; i <= 5; i++) {
                z.putNextEntry(new java.util.zip.ZipEntry("ppt/slides/slide" + i + ".xml"));
                z.write(chunk);
                z.closeEntry();
            }
        }
        try { DocumentConverter.convert("bomb.pptx", out.toByteArray()); fail("expected exception"); }
        catch (IllegalArgumentException e) { assertTrue(e.getMessage().contains("total uncompressed")); }
    }
}
