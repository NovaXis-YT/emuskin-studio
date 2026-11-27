#include "qt_dynamic.h"
#include "theme_config.h"

#include <Windows.h>
#include <atomic>
#include <string>

namespace {

constexpr UINT WM_EMUSKIN_APPLY = WM_APP + 0x4E53;

emuskin::QtApi g_qt;
std::wstring g_themeDir;
HWND g_mainHwnd = nullptr;
WNDPROC g_origWndProc = nullptr;
std::atomic<bool> g_running{true};
bool g_rccLoaded = false;

std::wstring utf8ToWide(const std::string& s) {
    if (s.empty()) return {};
    int len = MultiByteToWideChar(CP_UTF8, 0, s.c_str(), static_cast<int>(s.size()), nullptr, 0);
    std::wstring w(len, L'\0');
    MultiByteToWideChar(CP_UTF8, 0, s.c_str(), static_cast<int>(s.size()), w.data(), len);
    return w;
}

void applyOnQtThread() {
    auto cfg = emuskin::loadThemeConfig(g_themeDir);

    if (!g_rccLoaded && !cfg.customRccPath.empty()) {
        if (emuskin::registerRccFile(g_qt, cfg.customRccPath)) {
            g_rccLoaded = true;
        }
    }

    if (!cfg.styleQss.empty()) {
        emuskin::applyStyleSheet(g_qt, cfg.styleQss);
    }

    emuskin::styleEmulatorWindows(g_mainHwnd, utf8ToWide(cfg.windowTitle), cfg.darkTitlebar);
    emuskin::writeUiDump(g_qt, g_mainHwnd, g_themeDir + L"\\ui_dump.json");
}

LRESULT CALLBACK hookWndProc(HWND hwnd, UINT msg, WPARAM wParam, LPARAM lParam) {
    if (msg == WM_EMUSKIN_APPLY) {
        applyOnQtThread();
        return 0;
    }
    return CallWindowProcW(g_origWndProc, hwnd, msg, wParam, lParam);
}

HWND findMainProcessWindow() {
    struct Search {
        DWORD pid;
        HWND best;
    } s{GetCurrentProcessId(), nullptr};

    EnumWindows(
        [](HWND hwnd, LPARAM lp) -> BOOL {
            auto* st = reinterpret_cast<Search*>(lp);
            DWORD pid = 0;
            GetWindowThreadProcessId(hwnd, &pid);
            if (pid == st->pid && IsWindowVisible(hwnd)) {
                RECT rc{};
                GetWindowRect(hwnd, &rc);
                if ((rc.right - rc.left) > 300 && (rc.bottom - rc.top) > 200) {
                    st->best = hwnd;
                    return FALSE;
                }
            }
            return TRUE;
        },
        reinterpret_cast<LPARAM>(&s));

    return s.best;
}

DWORD WINAPI workerThread(LPVOID) {
    g_themeDir = emuskin::resolveThemeDir();

    // Wait for Qt Core & main window
    for (int i = 0; i < 60 && g_running.load(); ++i) {
        if (g_qt.resolve()) {
            g_mainHwnd = findMainProcessWindow();
            if (g_mainHwnd) break;
        }
        Sleep(250);
    }

    if (!g_mainHwnd || !g_qt.isReady()) {
        emuskin::writeUiDump(g_qt, g_mainHwnd, g_themeDir + L"\\ui_dump.json");
        return 0;
    }

    // Subclass main Qt window to execute Qt API calls safely on the GUI thread
    g_origWndProc = reinterpret_cast<WNDPROC>(
        SetWindowLongPtrW(g_mainHwnd, GWLP_WNDPROC, reinterpret_cast<LONG_PTR>(hookWndProc)));

    SendMessageW(g_mainHwnd, WM_EMUSKIN_APPLY, 0, 0);

    // Hot-reload loop: watch style.qss & theme.json for modifications
    const std::wstring qssPath = g_themeDir + L"\\style.qss";
    const std::wstring jsonPath = g_themeDir + L"\\theme.json";
    auto lastQss = emuskin::getFileModTime(qssPath);
    auto lastJson = emuskin::getFileModTime(jsonPath);

    while (g_running.load() && IsWindow(g_mainHwnd)) {
        Sleep(500);
        auto curQss = emuskin::getFileModTime(qssPath);
        auto curJson = emuskin::getFileModTime(jsonPath);
        if (curQss != lastQss || curJson != lastJson) {
            lastQss = curQss;
            lastJson = curJson;
            PostMessageW(g_mainHwnd, WM_EMUSKIN_APPLY, 0, 0);
        }
    }

    return 0;
}

} // namespace

BOOL APIENTRY DllMain(HMODULE hModule, DWORD ul_reason_for_call, LPVOID) {
    if (ul_reason_for_call == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(hModule);
        HANDLE hThread = CreateThread(nullptr, 0, workerThread, nullptr, 0, nullptr);
        if (hThread) CloseHandle(hThread);
    } else if (ul_reason_for_call == DLL_PROCESS_DETACH) {
        g_running.store(false);
    }
    return TRUE;
}
