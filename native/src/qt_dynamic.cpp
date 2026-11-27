#include "qt_dynamic.h"

#include <dwmapi.h>
#include <fstream>
#include <sstream>

#ifndef DWMWA_USE_IMMERSIVE_DARK_MODE
#define DWMWA_USE_IMMERSIVE_DARK_MODE 20
#endif

namespace emuskin {

namespace {

template <typename Fn>
Fn resolveAny(HMODULE mod, std::initializer_list<const char*> names) {
    if (!mod) return nullptr;
    for (const char* n : names) {
        if (auto* p = reinterpret_cast<Fn>(GetProcAddress(mod, n))) {
            return p;
        }
    }
    return nullptr;
}

std::string jsonEscape(const std::string& s) {
    std::string out;
    out.reserve(s.size() + 8);
    for (char c : s) {
        switch (c) {
            case '"': out += "\\\""; break;
            case '\\': out += "\\\\"; break;
            case '\n': out += "\\n"; break;
            case '\r': out += "\\r"; break;
            case '\t': out += "\\t"; break;
            default: out += c; break;
        }
    }
    return out;
}

std::string wideToUtf8(const std::wstring& w) {
    if (w.empty()) return {};
    int len = WideCharToMultiByte(CP_UTF8, 0, w.c_str(), static_cast<int>(w.size()), nullptr, 0, nullptr, nullptr);
    std::string s(len, '\0');
    WideCharToMultiByte(CP_UTF8, 0, w.c_str(), static_cast<int>(w.size()), s.data(), len, nullptr, nullptr);
    return s;
}

} // namespace

bool QtApi::resolve() {
    core = GetModuleHandleW(L"Qt5Core.dll");
    if (core) {
        version = QtVersion::Qt5;
        gui = GetModuleHandleW(L"Qt5Gui.dll");
        widgets = GetModuleHandleW(L"Qt5Widgets.dll");
        qml = GetModuleHandleW(L"Qt5Qml.dll");
        quick = GetModuleHandleW(L"Qt5Quick.dll");
    } else {
        core = GetModuleHandleW(L"Qt6Core.dll");
        if (core) {
            version = QtVersion::Qt6;
            gui = GetModuleHandleW(L"Qt6Gui.dll");
            widgets = GetModuleHandleW(L"Qt6Widgets.dll");
            qml = GetModuleHandleW(L"Qt6Qml.dll");
            quick = GetModuleHandleW(L"Qt6Quick.dll");
        }
    }

    if (!core) return false;

    qstring_ctor = resolveAny<QStringCtorFn>(core, {
        "??0QString@@QEAA@PEBD@Z",
        "??0QString@@QEAA@AEBVQByteArray@@@Z"
    });
    qstring_dtor = resolveAny<QStringDtorFn>(core, {
        "??1QString@@QEAA@XZ"
    });
    qcoreapp_instance = resolveAny<QCoreAppInstanceFn>(core, {
        "?instance@QCoreApplication@@SAPEAV1@XZ"
    });
    qresource_register = resolveAny<QResourceRegisterFn>(core, {
        "?registerResource@QResource@@SA_NAEBVQString@@0@Z"
    });
    qobject_metaobject = resolveAny<QObjectMetaObjectFn>(core, {
        "?metaObject@QObject@@UEBAPEBUQMetaObject@@XZ"
    });
    qmetaobject_classname = resolveAny<QMetaObjectClassNameFn>(core, {
        "?className@QMetaObject@@QEBAPEBDXZ"
    });

    if (widgets) {
        qapp_set_stylesheet = resolveAny<QAppSetStyleSheetFn>(widgets, {
            "?setStyleSheet@QApplication@@QEAAXAEBVQString@@@Z"
        });
        qwidget_set_window_title = resolveAny<QWidgetSetWindowTitleFn>(widgets, {
            "?setWindowTitle@QWidget@@QEAAXAEBVQString@@@Z"
        });
        qwidget_set_visible = resolveAny<QWidgetSetVisibleFn>(widgets, {
            "?setVisible@QWidget@@UEAAX_N@Z"
        });
        qwidget_is_visible = resolveAny<QWidgetIsVisibleFn>(widgets, {
            "?isVisible@QWidget@@QEBA_NXZ"
        });
        qwidget_winid = resolveAny<QWidgetWinIdFn>(widgets, {
            "?winId@QWidget@@QEBA_KXZ"
        });
    }

    return isReady();
}

bool QtApi::isReady() const {
    return core != nullptr && qstring_ctor != nullptr && qstring_dtor != nullptr && qcoreapp_instance != nullptr;
}

ScopedQString::ScopedQString(const QtApi& api, const char* utf8) : api_(api) {
    if (api_.qstring_ctor && utf8) {
        api_.qstring_ctor(buf_, utf8);
        constructed_ = true;
    }
}

ScopedQString::~ScopedQString() {
    if (constructed_ && api_.qstring_dtor) {
        api_.qstring_dtor(buf_);
    }
}

bool applyStyleSheet(const QtApi& api, const std::string& qss) {
    if (!api.isReady() || !api.qapp_set_stylesheet) return false;
    void* app = api.qcoreapp_instance();
    if (!app) return false;

    ScopedQString qstr(api, qss.c_str());
    api.qapp_set_stylesheet(app, qstr.ptr());
    return true;
}

bool registerRccFile(const QtApi& api, const std::string& rccPathUtf8) {
    if (!api.isReady() || !api.qresource_register || rccPathUtf8.empty()) return false;
    ScopedQString qPath(api, rccPathUtf8.c_str());
    ScopedQString qRoot(api, "");
    return api.qresource_register(qPath.ptr(), qRoot.ptr());
}

void styleEmulatorWindows(HWND mainHwnd, const std::wstring& title, bool darkTitlebar) {
    if (!mainHwnd || !IsWindow(mainHwnd)) return;

    BOOL dark = darkTitlebar ? TRUE : FALSE;
    DwmSetWindowAttribute(mainHwnd, DWMWA_USE_IMMERSIVE_DARK_MODE, &dark, sizeof(dark));

    if (!title.empty()) {
        SetWindowTextW(mainHwnd, title.c_str());
    }
}

namespace {
struct EnumCtx {
    DWORD pid;
    std::vector<HWND> hwnds;
};

BOOL CALLBACK enumWinProc(HWND hwnd, LPARAM lParam) {
    auto* ctx = reinterpret_cast<EnumCtx*>(lParam);
    DWORD winPid = 0;
    GetWindowThreadProcessId(hwnd, &winPid);
    if (winPid == ctx->pid && IsWindowVisible(hwnd)) {
        ctx->hwnds.push_back(hwnd);
    }
    return TRUE;
}
} // namespace

void writeUiDump(const QtApi& api, HWND mainHwnd, const std::wstring& outPath) {
    EnumCtx ctx{GetCurrentProcessId(), {}};
    EnumWindows(enumWinProc, reinterpret_cast<LPARAM>(&ctx));

    std::ostringstream ss;
    ss << "{\n";
    ss << "  \"qt_version\": " << static_cast<int>(api.version) << ",\n";
    ss << "  \"qt_ready\": " << (api.isReady() ? "true" : "false") << ",\n";
    ss << "  \"has_qapp_stylesheet\": " << (api.qapp_set_stylesheet ? "true" : "false") << ",\n";
    ss << "  \"has_qml\": " << (api.qml ? "true" : "false") << ",\n";
    ss << "  \"has_quick\": " << (api.quick ? "true" : "false") << ",\n";
    ss << "  \"main_hwnd\": \"" << reinterpret_cast<uintptr_t>(mainHwnd) << "\",\n";
    ss << "  \"windows\": [\n";

    for (size_t i = 0; i < ctx.hwnds.size(); ++i) {
        HWND h = ctx.hwnds[i];
        wchar_t cls[256]{};
        wchar_t ttl[512]{};
        GetClassNameW(h, cls, 255);
        GetWindowTextW(h, ttl, 511);
        RECT rc{};
        GetWindowRect(h, &rc);

        ss << "    {\n";
        ss << "      \"hwnd\": \"" << reinterpret_cast<uintptr_t>(h) << "\",\n";
        ss << "      \"class\": \"" << jsonEscape(wideToUtf8(cls)) << "\",\n";
        ss << "      \"title\": \"" << jsonEscape(wideToUtf8(ttl)) << "\",\n";
        ss << "      \"rect\": [" << rc.left << ", " << rc.top << ", "
           << (rc.right - rc.left) << ", " << (rc.bottom - rc.top) << "]\n";
        ss << "    }" << (i + 1 < ctx.hwnds.size() ? "," : "") << "\n";
    }

    ss << "  ]\n";
    ss << "}\n";

    std::ofstream f(outPath, std::ios::binary | std::ios::trunc);
    if (f.is_open()) {
        const std::string data = ss.str();
        f.write(data.data(), static_cast<std::streamsize>(data.size()));
    }
}

} // namespace emuskin
