cmake_minimum_required(VERSION 3.20)

add_library(bs_ui_hook SHARED
    src/dllmain.cpp
    src/qt_dynamic.cpp
    src/theme_config.cpp
)

target_include_directories(bs_ui_hook PRIVATE include)
target_compile_definitions(bs_ui_hook PRIVATE UNICODE _UNICODE WIN32_LEAN_AND_MEAN NOMINMAX)
target_link_libraries(bs_ui_hook PRIVATE user32 dwmapi)

add_executable(emuskin_injector
    src/injector.cpp
)
target_compile_definitions(emuskin_injector PRIVATE UNICODE _UNICODE WIN32_LEAN_AND_MEAN NOMINMAX)
target_link_libraries(emuskin_injector PRIVATE user32 advapi32)
