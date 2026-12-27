/* Exercise the installed public API, including callbacks during conversion. */
#include <assert.h>
#include <string.h>
#include <wkhtmltox/pdf.h>
#include <wkhtmltox/image.h>

static int debug_seen, info_seen;
static const char *html = "<script>console.log('API_MARKER')</script><p>Report</p>";

static void pdf_debug(wkhtmltopdf_converter *converter, const char *msg) {
    if (converter && *msg) debug_seen = 1;
}
static void pdf_info(wkhtmltopdf_converter *converter, const char *msg) {
    if (converter && strstr(msg, "API_MARKER")) info_seen = 1;
}
static void image_debug(wkhtmltoimage_converter *converter, const char *msg) {
    if (converter && *msg) debug_seen = 1;
}
static void image_info(wkhtmltoimage_converter *converter, const char *msg) {
    if (converter && strstr(msg, "API_MARKER")) info_seen = 1;
}

/* A missing local SVG must affect the HTTP error code only in abort mode. */
static void missing_media(const char *policy, int expect_error) {
    wkhtmltopdf_object_settings *object = wkhtmltopdf_create_object_settings();
    char value[16];
    assert(wkhtmltopdf_get_object_setting(object, "load.mediaLoadErrorHandling", value, sizeof value));
    assert(!strcmp(value, "ignore"));
    assert(wkhtmltopdf_set_object_setting(object, "load.mediaLoadErrorHandling", policy));
    assert(wkhtmltopdf_get_object_setting(object, "load.loadErrorHandling", value, sizeof value));
    assert(!strcmp(value, "abort"));
    assert(wkhtmltopdf_set_object_setting(object, "load.blockLocalFileAccess", "false"));
    wkhtmltopdf_converter *pdf = wkhtmltopdf_create_converter(wkhtmltopdf_create_global_settings());
    wkhtmltopdf_add_object(pdf, object, "<p>Report</p><img src='file:///dev/null/missing.svg'>");
    wkhtmltopdf_convert(pdf);
    assert((wkhtmltopdf_http_error_code(pdf) != 0) == expect_error);
    wkhtmltopdf_destroy_converter(pdf);
}

int main(void) {
    const unsigned char *data;
    assert(wkhtmltopdf_init(0));
    wkhtmltopdf_global_settings *global = wkhtmltopdf_create_global_settings();
    wkhtmltopdf_object_settings *object = wkhtmltopdf_create_object_settings();
    assert(wkhtmltopdf_set_global_setting(global, "logLevel", "debug"));
    assert(wkhtmltopdf_set_object_setting(object, "load.debugJavascript", "true"));
    wkhtmltopdf_converter *pdf = wkhtmltopdf_create_converter(global);
    wkhtmltopdf_set_debug_callback(pdf, pdf_debug);
    wkhtmltopdf_set_info_callback(pdf, pdf_info);
    wkhtmltopdf_add_object(pdf, object, html);
    assert(wkhtmltopdf_convert(pdf));
    assert(wkhtmltopdf_get_output(pdf, &data) > 4 && !memcmp(data, "%PDF", 4));
    assert(debug_seen && info_seen);
    wkhtmltopdf_destroy_converter(pdf);

    debug_seen = info_seen = 0;
    wkhtmltoimage_global_settings *settings = wkhtmltoimage_create_global_settings();
    assert(wkhtmltoimage_set_global_setting(settings, "logLevel", "debug"));
    assert(wkhtmltoimage_set_global_setting(settings, "fmt", "png"));
    assert(wkhtmltoimage_set_global_setting(settings, "loadPage.debugJavascript", "true"));
    wkhtmltoimage_converter *image = wkhtmltoimage_create_converter(settings, html);
    wkhtmltoimage_set_debug_callback(image, image_debug);
    wkhtmltoimage_set_info_callback(image, image_info);
    assert(wkhtmltoimage_convert(image));
    assert(wkhtmltoimage_get_output(image, &data) > 4 && !memcmp(data, "\211PNG", 4));
    assert(debug_seen && info_seen);
    wkhtmltoimage_destroy_converter(image);
    missing_media("ignore", 0);
    missing_media("abort", 1);
    wkhtmltopdf_deinit();
    return 0;
}
