// The public C++ parsers accept a null status pointer, including on failure.
#include "loadsettings.hh"
#include <cassert>

int main() {
    using namespace wkhtmltopdf::settings;
    bool ok = true;
    assert(strToLoadErrorHandling("bad", &ok) == LoadPage::abort && !ok);
    assert(strToLoadErrorHandling("bad") == LoadPage::abort);
    assert(strToProxy("localhost:65536", &ok).port == 1080 && !ok);
    assert(strToProxy("localhost:-1").port == 1080);
    assert(strToProxy("localhost:65535", &ok).port == 65535 && ok);
}
