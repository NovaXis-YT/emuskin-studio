#include "theme_config.h"

#include <Windows.h>
#include <fstream>
#include <sstream>

namespace emuskin {

namespace {

std::string readTextFile(const std::wstring& path) {
    std::ifstream f(path, std::ios::binary);
    if (!f.is_open()) return {};
    std::ostringstream ss;
    ss << f.rdbuf();
    return ss.str();
}

std::string extractJsonString(const std::string& json, const std::string& key) {
    const std::string needle = "\"" + key + "\"";
    auto pos = json.find(needle);
    if (pos == std::string::npos) return {};
    pos = json.find(':', pos + needle.size());
    if (pos == std::string::npos) return {};
    pos = json.find('"', pos + 1);
    if (pos == std::string::npos) return {};
    auto end = pos + 1;
    while (end < json.size()) {
        if (json[end] == '"' && json[end - 1] != '\\') break;
        ++end;
    }
    if (end >= json.size()) return {};
    return json.substr(pos + 1, end - pos - 1);
}

bool extractJsonBool(const std::string& json, const std::string& key, bool defVal) {
    const std::string needle = "\"" + key + "\"";
    auto pos = json.find(needle);
    if (pos == std::string::npos) return defVal;
    pos = json.find(':', pos + needle.size());
    if (pos == std::string::npos) return defVal;
    auto sub = json.substr(pos + 1, 16);
    if (sub.find("true") != std::string::npos) return true;
    if (sub.find("false") != std::string::npos) return false;
    return defVal;
}

} // namespace

std::wstring resolveThemeDir() {
    wchar_t buf[MAX_PATH]{};
    DWORD len = GetEnvironmentVariableW(L"EMUSKIN_THEME_DIR", buf, MAX_PATH);
    if (len > 0 && len < MAX_PATH) {
        return std::wstring(buf, len);
    }
    return L"C:\\ProgramData\\EmuSkin\\active_theme";
}

ThemeConfig loadThemeConfig(const std::wstring& themeDir) {
    ThemeConfig cfg;
    const std::string json = readTextFile(themeDir + L"\\theme.json");
    if (!json.empty()) {
        cfg.windowTitle = extractJsonString(json, "window_title");
        cfg.darkTitlebar = extractJsonBool(json, "dark_titlebar", true);
        cfg.customRccPath = extractJsonString(json, "custom_rcc_path");
    }
    cfg.styleQss = readTextFile(themeDir + L"\\style.qss");
    return cfg;
}

unsigned long long getFileModTime(const std::wstring& path) {
    WIN32_FILE_ATTRIBUTE_DATA data{};
    if (!GetFileAttributesExW(path.c_str(), GetFileExInfoStandard, &data)) {
        return 0;
    }
    ULARGE_INTEGER ui{};
    ui.LowPart = data.ftLastWriteTime.dwLowDateTime;
    ui.HighPart = data.ftLastWriteTime.dwHighDateTime;
    return ui.QuadPart;
}

} // namespace emuskin
