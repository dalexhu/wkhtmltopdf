/* Check repeated in-memory conversions in a process without a Qt event loop. */
#ifdef NDEBUG
#error "This test requires assertions"
#endif
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#ifdef __APPLE__
#include <mach/mach.h>
#endif
#include <wkhtmltox/pdf.h>

static long resident_bytes(void) {
#ifdef __APPLE__
    mach_task_basic_info_data_t info;
    mach_msg_type_number_t count = MACH_TASK_BASIC_INFO_COUNT;
    assert(task_info(mach_task_self(), MACH_TASK_BASIC_INFO, (task_info_t)&info, &count) == KERN_SUCCESS);
    return (long)info.resident_size;
#else
    FILE *file = fopen("/proc/self/statm", "r");
    long pages;
    assert(file && fscanf(file, "%*d%ld", &pages) == 1);
    fclose(file);
    return pages * sysconf(_SC_PAGESIZE);
#endif
}

int main(int argc, char **argv) {
    int soak = argc == 2 && !strcmp(argv[1], "--soak");
    if (argc != 1 && !soak) {
        fprintf(stderr, "Usage: %s [--soak]\n", argv[0]);
        return 2;
    }
    const int iterations = soak ? 2048 : 56;
    long baseline = 0, peak = 0;
    /* Give each converter a sizable output buffer without external assets. */
    const char *html = "<canvas width='1024' height='768'></canvas><script>"
        "var c=document.querySelector('canvas').getContext('2d'),p=c.createImageData(1024,768);"
        "for(var i=0;i<p.data.length;i++)p.data[i]=i%4==3?255:(i*71^(i>>9))&255;"
        "c.putImageData(p,0,0);</script>";
    assert(wkhtmltopdf_init(0));
    long warm = 0, output = 0;
    for (int i = 0; i < iterations; ++i) {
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
        if (soak && (i + 1) % 128 == 0) {
            long rss = resident_bytes();
            if (!baseline) baseline = rss;
            if (rss > peak) peak = rss;
            fprintf(stderr, "PDF soak conversions=%d rss=%ld delta=%ld\n",
                    i + 1, rss, rss - baseline);
        }
    }
    /* Allow allocator and cache growth, but not retaining every PDF. */
    long growth = resident_bytes() - warm;
    fprintf(stderr, "PDF lifetime test: RSS delta %ld bytes for %ld output bytes\n", growth, output);
    assert(output > 16 * 1024 * 1024 && growth < output / 2);
    if (soak) {
        /* An absolute budget prevents long runs from masking gradual growth. */
        fprintf(stderr, "PDF soak sampled peak growth=%ld bytes\n", peak - baseline);
        assert(peak - baseline < 32L * 1024 * 1024);
    }
    wkhtmltopdf_deinit();
    return 0;
}
