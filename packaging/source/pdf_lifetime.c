/* Check repeated in-memory conversions in a process without a Qt event loop. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <wkhtmltox/pdf.h>

static long resident_bytes(void) {
    FILE *file = fopen("/proc/self/statm", "r");
    long pages;
    assert(file && fscanf(file, "%*d%ld", &pages) == 1);
    fclose(file);
    return pages * sysconf(_SC_PAGESIZE);
}

int main(void) {
    /* Give each converter a sizable output buffer without external assets. */
    const char *html = "<canvas width='1024' height='768'></canvas><script>"
        "var c=document.querySelector('canvas').getContext('2d'),p=c.createImageData(1024,768);"
        "for(var i=0;i<p.data.length;i++)p.data[i]=i%4==3?255:(i*71^(i>>9))&255;"
        "c.putImageData(p,0,0);</script>";
    assert(wkhtmltopdf_init(0));
    long warm = 0, output = 0;
    for (int i = 0; i < 56; ++i) {
        wkhtmltopdf_converter *pdf = wkhtmltopdf_create_converter(wkhtmltopdf_create_global_settings());
        wkhtmltopdf_object_settings *obj = wkhtmltopdf_create_object_settings();
        assert(wkhtmltopdf_set_object_setting(obj, "load.jsdelay", "0"));
        wkhtmltopdf_add_object(pdf, obj, html);
        assert(wkhtmltopdf_convert(pdf));
        const unsigned char *data;
        long len = wkhtmltopdf_get_output(pdf, &data);
        assert(len > 4 && !memcmp(data, "%PDF", 4));
        wkhtmltopdf_destroy_converter(pdf);
        if (i == 7) warm = resident_bytes();
        if (i >= 8) output += len;
    }
    /* Allow allocator and cache growth, but not retaining every PDF. */
    long growth = resident_bytes() - warm;
    fprintf(stderr, "PDF lifetime test: RSS delta %ld bytes for %ld output bytes\n", growth, output);
    assert(output > 16 * 1024 * 1024 && growth < output / 2);
    wkhtmltopdf_deinit();
    return 0;
}
