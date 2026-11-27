#include <Windows.h>
#include <cstdlib>
#include <iostream>
#include <string>

static bool injectDll(DWORD pid, const std::wstring& dllPath) {
    HANDLE hProc = OpenProcess(
        PROCESS_CREATE_THREAD | PROCESS_QUERY_INFORMATION | PROCESS_VM_OPERATION | PROCESS_VM_WRITE | PROCESS_VM_READ,
        FALSE,
        pid);
    if (!hProc) {
        std::wcerr << L"OpenProcess failed (error " << GetLastError() << L"). Try running as Administrator.\n";
        return false;
    }

    const size_t bytes = (dllPath.size() + 1) * sizeof(wchar_t);
    LPVOID remoteMem = VirtualAllocEx(hProc, nullptr, bytes, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    if (!remoteMem) {
        std::wcerr << L"VirtualAllocEx failed (error " << GetLastError() << L").\n";
        CloseHandle(hProc);
        return false;
    }

    if (!WriteProcessMemory(hProc, remoteMem, dllPath.c_str(), bytes, nullptr)) {
        std::wcerr << L"WriteProcessMemory failed (error " << GetLastError() << L").\n";
        VirtualFreeEx(hProc, remoteMem, 0, MEM_RELEASE);
        CloseHandle(hProc);
        return false;
    }

    HMODULE hKernel = GetModuleHandleW(L"kernel32.dll");
    auto loadLib = reinterpret_cast<LPTHREAD_START_ROUTINE>(GetProcAddress(hKernel, "LoadLibraryW"));
    HANDLE hThread = CreateRemoteThread(hProc, nullptr, 0, loadLib, remoteMem, 0, nullptr);
    if (!hThread) {
        std::wcerr << L"CreateRemoteThread failed (error " << GetLastError() << L").\n";
        VirtualFreeEx(hProc, remoteMem, 0, MEM_RELEASE);
        CloseHandle(hProc);
        return false;
    }

    WaitForSingleObject(hThread, 10000);
    DWORD exitCode = 0;
    GetExitCodeThread(hThread, &exitCode);

    CloseHandle(hThread);
    VirtualFreeEx(hProc, remoteMem, 0, MEM_RELEASE);
    CloseHandle(hProc);

    if (exitCode == 0) {
        std::wcerr << L"Remote LoadLibraryW returned NULL.\n";
        return false;
    }
    return true;
}

int wmain(int argc, wchar_t* argv[]) {
    DWORD pid = 0;
    std::wstring dllPath;

    for (int i = 1; i < argc; ++i) {
        std::wstring arg = argv[i];
        if (arg == L"--pid" && i + 1 < argc) {
            pid = static_cast<DWORD>(_wtoi(argv[++i]));
        } else if (arg == L"--dll" && i + 1 < argc) {
            dllPath = argv[++i];
        }
    }

    if (pid == 0 || dllPath.empty()) {
        std::wcerr << L"Usage: emuskin_injector.exe --pid <PID> --dll <path_to_bs_ui_hook.dll>\n";
        return 1;
    }

    if (!injectDll(pid, dllPath)) {
        return 2;
    }

    std::wcout << L"Successfully injected " << dllPath << L" into PID " << pid << L"\n";
    return 0;
}
