#pragma once

#include <Windows.h>
#include <cstdint>
#include <string>
#include <vector>

namespace emuskin {

enum class QtVersion {
    Unknown = 0,
    Qt5 = 5,
    Qt6 = 6
};

struct QtApi {
    QtVersion version = QtVersion::Unknown;
    HMODULE core = nullptr;
    HMODULE gui = nullptr;
    HMODULE widgets = nullptr;
    HMODULE qml = nullptr;
    HMODULE quick = nullptr;

    // QString(const char*) & ~QString()
    using QStringCtorFn = void(__fastcall*)(void* self, const char* utf8);
    using QStringDtorFn = void(__fastcall*)(void* self);
    using QStringToUtf8Fn = void(__fastcall*)(const void* self, void* outByteArray); // or QByteArray

    // QCoreApplication / QApplication
    using QCoreAppInstanceFn = void*(__fastcall*)();
    using QAppSetStyleSheetFn = void(__fastcall*)(void* qapp, const void* qstring);
    using QResourceRegisterFn = bool(__fastcall*)(const void* qstringPath, const void* qstringRoot);

    // QObject / QWidget
    using QObjectMetaObjectFn = const void*(__fastcall*)(const void* obj);
    using QMetaObjectClassNameFn = const char*(__fastcall*)(const void* metaObj);
    using QObjectObjectNameFn = void(__fastcall*)(const void* obj, void* outQString); // ABI varies; we use safe helpers
    using QObjectChildrenFn = const void*(__fastcall*)(const void* obj);
    using QWidgetSetWindowTitleFn = void(__fastcall*)(void* widget, const void* qstring);
    using QWidgetSetVisibleFn = void(__fastcall*)(void* widget, bool visible);
    using QWidgetIsVisibleFn = bool(__fastcall*)(const void* widget);
    using QWidgetWinIdFn = uintptr_t(__fastcall*)(const void* widget);

    QStringCtorFn qstring_ctor = nullptr;
    QStringDtorFn qstring_dtor = nullptr;
    QCoreAppInstanceFn qcoreapp_instance = nullptr;
    QAppSetStyleSheetFn qapp_set_stylesheet = nullptr;
    QResourceRegisterFn qresource_register = nullptr;
    QObjectMetaObjectFn qobject_metaobject = nullptr;
    QMetaObjectClassNameFn qmetaobject_classname = nullptr;
    QWidgetSetWindowTitleFn qwidget_set_window_title = nullptr;
    QWidgetSetVisibleFn qwidget_set_visible = nullptr;
    QWidgetIsVisibleFn qwidget_is_visible = nullptr;
    QWidgetWinIdFn qwidget_winid = nullptr;

    // QApplication::topLevelWidgets() returns QList<QWidget*> by value
    void* qapp_top_level_widgets = nullptr;

    bool resolve();
    bool isReady() const;
};

// RAII wrapper for a Qt QString constructed on an aligned buffer (safe for Qt5 & Qt6 x64).
class ScopedQString {
public:
    ScopedQString(const QtApi& api, const char* utf8);
    ~ScopedQString();
    ScopedQString(const ScopedQString&) = delete;
    ScopedQString& operator=(const ScopedQString&) = delete;

    const void* ptr() const { return buf_; }

private:
    const QtApi& api_;
    alignas(16) uint8_t buf_[64]{};
    bool constructed_ = false;
};

// Apply QSS string to QApplication::instance() (MUST be called on Qt GUI thread).
bool applyStyleSheet(const QtApi& api, const std::string& qss);

// Register an external .rcc resource file (MUST be called on Qt GUI thread).
bool registerRccFile(const QtApi& api, const std::string& rccPathUtf8);

// Find top-level Qt windows via Win32 EnumThreadWindows + DWM dark titlebar styling.
void styleEmulatorWindows(HWND mainHwnd, const std::wstring& title, bool darkTitlebar);

// Dump basic Win32 + Qt module diagnostics to ui_dump.json.
void writeUiDump(const QtApi& api, HWND mainHwnd, const std::wstring& outPath);

} // namespace emuskin
