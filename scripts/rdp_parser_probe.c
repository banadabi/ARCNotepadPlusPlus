#include <stdio.h>
#include <freerdp/client/file.h>
#include <freerdp/settings.h>
int main(int argc, char** argv) {
    if (argc != 2) return 2;
    rdpFile* file = freerdp_client_rdp_file_new();
    rdpSettings* settings = freerdp_settings_new(0);
    if (!file || !settings) return 3;
    BOOL parsed = freerdp_client_parse_rdp_file(file, argv[1]);
    BOOL populated = parsed && freerdp_client_populate_settings_from_rdp_file(file, settings);
    const char* program = freerdp_settings_get_string(settings, FreeRDP_RemoteApplicationProgram);
    printf("parsed=%d populated=%d remoteapp=%d program_present=%d\n", parsed, populated,
           freerdp_settings_get_bool(settings, FreeRDP_RemoteApplicationMode), program && *program);
    freerdp_client_rdp_file_free(file);
    freerdp_settings_free(settings);
    return 0;
}
