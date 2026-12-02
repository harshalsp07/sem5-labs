#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <unistd.h>

#include "io_helpers.h"
#include "net_helpers.h"

#define PORT 8080
#define CHUNK 4096
#define MAX_NAME 255
#define LINE_MAX 1024

static int ask(const char *prompt, char *out, size_t cap)
{
    printf("%s", prompt);
    fflush(stdout);
    if (!fgets(out, (int)cap, stdin))
        return -1;
    out[strcspn(out, "\r\n")] = '\0';
    return 0;
}

static int send_name(int fd, const char *name)
{
    size_t n = strlen(name);
    if (n == 0 || n > MAX_NAME)
        return -1;
    return send_u32(fd, (uint32_t)n) < 0 ? -1 : send_all(fd, name, n);
}

/* Server replies with: status(1), message length(4), message bytes. */
static int receive_status(int fd, char *message, size_t cap)
{
    uint8_t status;
    uint32_t len;
    if (recv_all(fd, &status, 1) < 0 || recv_u32(fd, &len) < 0)
        return -1;
    if (len >= cap)
        return -1;
    if (recv_all(fd, message, len) < 0)
        return -1;
    message[len] = '\0';
    return status == 0 ? 1 : 0; /* 1 = success, 0 = server-reported error */
}

static int upload_file(int sock)
{
    char path[LINE_MAX];
    if (ask("Local file to upload: ", path, sizeof path) < 0 || path[0] == '\0')
        return -1;

    const char *name = strrchr(path, '/');
    name = name ? name + 1 : path;
    if (strlen(name) == 0 || strlen(name) > MAX_NAME) {
        printf("Invalid file name\n");
        return 0;
    }

    int in = open(path, O_RDONLY);
    if (in < 0) {
        perror("open upload");
        return 0;
    }

    struct stat st;
    if (fstat(in, &st) < 0 || !S_ISREG(st.st_mode)) {
        printf("Not a regular file\n");
        close(in);
        return 0;
    }

    if (send_line(sock, "UPLOAD") < 0 || send_name(sock, name) < 0 ||
        send_u64(sock, (uint64_t)st.st_size) < 0) {
        close(in);
        return -1;
    }

    char buf[CHUNK];
    for (uint64_t left = (uint64_t)st.st_size; left > 0;) {
        size_t chunk = left < sizeof buf ? (size_t)left : sizeof buf;
        if (read_exact(in, buf, chunk) < 0 || send_all(sock, buf, chunk) < 0) {
            close(in);
            return -1;
        }
        left -= chunk;
    }
    close(in);

    char message[LINE_MAX];
    int result = receive_status(sock, message, sizeof message);
    if (result < 0) {
        printf("No upload response\n");
        return -1;
    }
    printf("[server] %s\n", message);
    return result ? 0 : -1;
}

static int download_file(int sock)
{
    char name[MAX_NAME + 1];
    if (ask("Remote file to download: ", name, sizeof name) < 0 ||
        name[0] == '\0')
        return -1;

    if (strchr(name, '/') || strcmp(name, ".") == 0 || strcmp(name, "..") == 0) {
        fprintf(stderr, "Use a single file name\n");
        return 0;
    }
    if (send_line(sock, "DOWNLOAD") < 0 || send_name(sock, name) < 0)
        return -1;

    char message[LINE_MAX];
    int result = receive_status(sock, message, sizeof message);
    if (result < 0) {
        printf("No download response\n");
        return -1;
    }
    printf("[server] %s\n", message);
    if (result == 0)
        return 0;

    uint64_t size;
    if (recv_u64(sock, &size) < 0) {
        printf("Missing file size\n");
        return -1;
    }

    char local[LINE_MAX];
    if (snprintf(local, sizeof local, "downloaded_%s", name) >= (int)sizeof local) {
        printf("Local name too long\n");
        return -1;
    }

    int out = open(local, O_WRONLY | O_CREAT | O_EXCL, 0644);
    if (out < 0) {
        perror("open download");
        return -1;
    }

    char buf[CHUNK];
    uint64_t left = size;
    while (left > 0) {
        size_t want = left < sizeof buf ? (size_t)left : sizeof buf;
        if (recv_all(sock, buf, want) < 0 || write_all(out, buf, want) < 0) {
            perror("receive/write download");
            close(out);
            unlink(local);
            return -1;
        }
        left -= want;
    }

    if (close(out) < 0) {
        perror("close download");
        unlink(local);
        return -1;
    }
    printf("Saved %llu bytes to %s\n", (unsigned long long)size, local);
    return 0;
}

int main(int argc, char *argv[])
{
    if (argc != 2) {
        fprintf(stderr, "Usage: %s <server-ip>\n", argv[0]);
        return EXIT_FAILURE;
    }

    int sock = socket(AF_INET, SOCK_STREAM, 0);
    if (sock < 0) {
        perror("socket");
        return EXIT_FAILURE;
    }

    struct sockaddr_in addr;
    memset(&addr, 0, sizeof addr);
    addr.sin_family = AF_INET;
    addr.sin_port = htons(PORT);
    if (inet_pton(AF_INET, argv[1], &addr.sin_addr) != 1) {
        fprintf(stderr, "Invalid IPv4 address\n");
        close(sock);
        return EXIT_FAILURE;
    }

    if (connect(sock, (struct sockaddr *)&addr, sizeof addr) < 0) {
        perror("connect");
        close(sock);
        return EXIT_FAILURE;
    }
    printf("Connected to %s:%d\n", argv[1], PORT);

    for (;;) {
        printf("\n====================================\n"
               "        FILE TRANSFER SYSTEM\n"
               "====================================\n"
               "1. Upload File\n"
               "2. Download File\n"
               "3. Exit\n"
               "====================================\n"
               "Choice: ");
        fflush(stdout);

        char line[32];
        if (!fgets(line, sizeof line, stdin))
            break;
        int choice = atoi(line);

        if (choice == 1) {
            if (upload_file(sock) < 0)
                break;
        } else if (choice == 2) {
            if (download_file(sock) < 0)
                break;
        } else if (choice == 3) {
            send_line(sock, "EXIT");
            break;
        } else {
            printf("Invalid choice\n");
        }
    }

    close(sock);
    return EXIT_SUCCESS;
}
