/*
 * network.c — Network Operations
 * Port scanning, tunneling, proxying
 */

#include "beacon.h"

// ─── Port Scanning ─────────────────────────────────────────────

typedef struct {
    char target[256];
    int port;
    int open;
} PORT_SCAN_RESULT;

DWORD WINAPI scan_port_thread(LPVOID param) {
    PORT_SCAN_RESULT* result = (PORT_SCAN_RESULT*)param;
    SOCKET sock = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
    if (sock == INVALID_SOCKET) {
        result->open = 0;
        return 0;
    }
    
    // Set timeout
    int timeout = 3000;
    setsockopt(sock, SOL_SOCKET, SO_RCVTIMEO, (char*)&timeout, sizeof(timeout));
    setsockopt(sock, SOL_SOCKET, SO_SNDTIMEO, (char*)&timeout, sizeof(timeout));
    
    struct sockaddr_in addr;
    addr.sin_family = AF_INET;
    addr.sin_port = htons(result->port);
    addr.sin_addr.s_addr = inet_addr(result->target);
    
    int conn = connect(sock, (struct sockaddr*)&addr, sizeof(addr));
    result->open = (conn == 0) ? 1 : 0;
    
    closesocket(sock);
    return 0;
}

char* scan_ports(const char* target, int start_port, int end_port, int max_threads) {
    char* result = malloc(65536);
    if (!result) return NULL;
    result[0] = '\0';
    
    HANDLE* threads = malloc(sizeof(HANDLE) * (end_port - start_port + 1));
    PORT_SCAN_RESULT* results = malloc(sizeof(PORT_SCAN_RESULT) * (end_port - start_port + 1));
    
    if (!threads || !results) {
        free(threads);
        free(results);
        return result;
    }
    
    int port_count = 0;
    for (int port = start_port; port <= end_port; port++) {
        strcpy(results[port_count].target, target);
        results[port_count].port = port;
        results[port_count].open = 0;
        
        threads[port_count] = CreateThread(NULL, 0, scan_port_thread,
                                          &results[port_count], 0, NULL);
        port_count++;
        
        // Throttle threads
        if (port_count % max_threads == 0) {
            WaitForMultipleObjects(max_threads, threads + port_count - max_threads,
                                  TRUE, 1000);
        }
    }
    
    // Wait for all threads
    WaitForMultipleObjects(port_count, threads, TRUE, INFINITE);
    
    // Collect results
    for (int i = 0; i < port_count; i++) {
        if (results[i].open) {
            char line[32];
            sprintf(line, "%d ", results[i].port);
            strcat(result, line);
        }
        CloseHandle(threads[i]);
    }
    
    free(threads);
    free(results);
    return result;
}

// ─── Network Tunneling ────────────────────────────────────────

int create_socks_tunnel(int local_port, const char* remote_host, int remote_port) {
    // SOCKS5 tunnel
    SOCKET listen_sock = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
    if (listen_sock == INVALID_SOCKET) return 0;
    
    struct sockaddr_in addr;
    addr.sin_family = AF_INET;
    addr.sin_addr.s_addr = INADDR_ANY;
    addr.sin_port = htons(local_port);
    
    if (bind(listen_sock, (struct sockaddr*)&addr, sizeof(addr)) == SOCKET_ERROR) {
        closesocket(listen_sock);
        return 0;
    }
    
    listen(listen_sock, 5);
    
    // Accept connections
    while (1) {
        SOCKET client_sock = accept(listen_sock, NULL, NULL);
        if (client_sock == INVALID_SOCKET) break;
        
        // Connect to remote
        SOCKET remote_sock = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
        struct sockaddr_in remote_addr;
        remote_addr.sin_family = AF_INET;
        remote_addr.sin_port = htons(remote_port);
        remote_addr.sin_addr.s_addr = inet_addr(remote_host);
        
        if (connect(remote_sock, (struct sockaddr*)&remote_addr, sizeof(remote_addr)) == 0) {
            // Forward data
            // Simplified: just copy data between sockets
            char buffer[8192];
            int bytes_read;
            
            while ((bytes_read = recv(client_sock, buffer, sizeof(buffer), 0)) > 0) {
                send(remote_sock, buffer, bytes_read, 0);
            }
        }
        
        closesocket(client_sock);
        closesocket(remote_sock);
    }
    
    closesocket(listen_sock);
    return 1;
}

// ─── Port Forwarding ──────────────────────────────────────────

int start_port_forward(int local_port, const char* remote_host, int remote_port) {
    // Simple port forwarder
    SOCKET listen_sock = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
    if (listen_sock == INVALID_SOCKET) return 0;
    
    struct sockaddr_in addr;
    addr.sin_family = AF_INET;
    addr.sin_addr.s_addr = INADDR_ANY;
    addr.sin_port = htons(local_port);
    
    if (bind(listen_sock, (struct sockaddr*)&addr, sizeof(addr)) == SOCKET_ERROR) {
        closesocket(listen_sock);
        return 0;
    }
    
    listen(listen_sock, 5);
    
    while (1) {
        SOCKET client_sock = accept(listen_sock, NULL, NULL);
        if (client_sock == INVALID_SOCKET) break;
        
        SOCKET remote_sock = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
        struct sockaddr_in remote_addr;
        remote_addr.sin_family = AF_INET;
        remote_addr.sin_port = htons(remote_port);
        remote_addr.sin_addr.s_addr = inet_addr(remote_host);
        
        if (connect(remote_sock, (struct sockaddr*)&remote_addr, sizeof(remote_addr)) == 0) {
            // Bidirectional forwarding
            // Simplified
            char buffer[8192];
            int bytes_read;
            while ((bytes_read = recv(client_sock, buffer, sizeof(buffer), 0)) > 0) {
                send(remote_sock, buffer, bytes_read, 0);
            }
        }
        
        closesocket(client_sock);
        closesocket(remote_sock);
    }
    
    closesocket(listen_sock);
    return 1;
}

// ─── DNS Tunneling ────────────────────────────────────────────

int dns_tunnel_query(const char* domain, unsigned char* response) {
    // Simplified DNS tunnel
    // Would implement full DNS protocol
    return 0;
}

// ─── HTTP Proxy ───────────────────────────────────────────────

int start_http_proxy(int port) {
    // HTTP proxy server
    SOCKET listen_sock = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
    if (listen_sock == INVALID_SOCKET) return 0;
    
    struct sockaddr_in addr;
    addr.sin_family = AF_INET;
    addr.sin_addr.s_addr = INADDR_ANY;
    addr.sin_port = htons(port);
    
    if (bind(listen_sock, (struct sockaddr*)&addr, sizeof(addr)) == SOCKET_ERROR) {
        closesocket(listen_sock);
        return 0;
    }
    
    listen(listen_sock, 5);
    
    while (1) {
        SOCKET client_sock = accept(listen_sock, NULL, NULL);
        if (client_sock == INVALID_SOCKET) break;
        
        // Handle HTTP CONNECT
        char buffer[4096];
        int bytes_read = recv(client_sock, buffer, sizeof(buffer) - 1, 0);
        if (bytes_read > 0) {
            buffer[bytes_read] = '\0';
            
            // Parse CONNECT request
            if (strstr(buffer, "CONNECT")) {
                // Extract host and port
                char* host_start = strstr(buffer, "CONNECT") + 8;
                char* host_end = strstr(host_start, " HTTP");
                if (host_end) {
                    *host_end = '\0';
                    
                    char* port_sep = strchr(host_start, ':');
                    if (port_sep) {
                        *port_sep = '\0';
                        int remote_port = atoi(port_sep + 1);
                        
                        // Connect to remote
                        SOCKET remote_sock = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
                        struct sockaddr_in remote_addr;
                        remote_addr.sin_family = AF_INET;
                        remote_addr.sin_port = htons(remote_port);
                        remote_addr.sin_addr.s_addr = inet_addr(host_start);
                        
                        if (connect(remote_sock, (struct sockaddr*)&remote_addr,
                                   sizeof(remote_addr)) == 0) {
                            // Send connection established
                            const char* response = "HTTP/1.1 200 Connection Established\r\n\r\n";
                            send(client_sock, response, (int)strlen(response), 0);
                            
                            // Forward data both ways
                            // Simplified
                        }
                        closesocket(remote_sock);
                    }
                }
            }
        }
        
        closesocket(client_sock);
    }
    
    closesocket(listen_sock);
    return 1;
}
