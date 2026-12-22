package org.yasoralabs.yasforma;
import org.junit.Test;
import static org.junit.Assert.*;
public final class DocumentConverterTest {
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
        catch(UnsupportedOperationException e){assertTrue(e.getMessage().contains("Windows"));}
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
}
