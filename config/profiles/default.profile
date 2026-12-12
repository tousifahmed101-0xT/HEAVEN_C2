# HAVEN C2 — Default Profile
# Malleable C2 profile for standard HTTP beaconing

set user_agent "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36";
set sleep 60;
set jitter 30;
set encryption "aes";
set xor_key 0xAA;
set base64_url_safe false;
set http_get_uri "/beacon/";
set http_post_uri "/beacon/";
set metadata_prepend "H";
set metadata_append "E";

http-get {
    header "Host" "localhost";
    header "Accept" "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8";
    header "Accept-Language" "en-US,en;q=0.5";
    header "Accept-Encoding" "gzip, deflate, br";
    header "Connection" "keep-alive";
    parameter "id" "beacon";
}

http-post {
    header "Host" "localhost";
    header "Content-Type" "application/octet-stream";
    header "Accept" "*/*";
    header "Accept-Encoding" "gzip, deflate, br";
    header "Connection" "keep-alive";
    parameter "task" "result";
}

metadata {
    prepend "H";
    append "E";
    xor 0xAA;
    base64 false;
    mask 0;
}

dns {
    domain "haven.local";
    subdomain "c2";
    record_types ["TXT", "A"];
}

tcp {
    port 4444;
}

smb {
    pipe "haven";
}
