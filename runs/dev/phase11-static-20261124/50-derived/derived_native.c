/* derived sample native library: carries made-up strings only */
const char derived_url[] = "https://native.derived.example.invalid/v2/native";
const char derived_path[] = "/api/native/status";
const char *derived_info(void) { return derived_url; }
