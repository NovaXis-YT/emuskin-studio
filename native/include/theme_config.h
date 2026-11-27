#pragma once

#include <string>
#include <vector>

namespace emuskin {

struct ThemeConfig {
    std::string windowTitle;
    bool darkTitlebar = true;
    std::string customRccPath;
    std::vector<std::string> hideObjectNames;
    std::string styleQss;
};

// Resolve active theme directory (EMUSKIN_THEME_DIR env -> DLL folder -> C:\ProgramData\EmuSkin\active_theme).
std::wstring resolveThemeDir();

// Load theme.json and style.qss from themeDir.
ThemeConfig loadThemeConfig(const std::wstring& themeDir);

// Get last write time of a file as uint64_t (0 if missing).
unsigned long long getFileModTime(const std::wstring& path);

} // namespace emuskin
