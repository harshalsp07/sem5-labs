#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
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
#define STORAGE "server_storage"
#define CHUNK 4096
#define MAX_NAME 255
#define MAX_FILE (256ULL * 1024ULL * 1024ULL)

static int valid_name(const char *name)
{
    size_t n = strlen(name);
    if (n == 0 || n > MAX_NAME)
        return 0;
    if (strcmp(name, ".") == 0 || strcmp(name, "..") == 0)
        return 0;
    if (strchr(name, '/') != NULL)
        return 0;
    return 1;
}

static int make_path(char *out, size_t cap, const char *name)
{
    int n = snprintf(out, cap, "%s/%s", STORAGE, name);
    return n > 0 && (size_t)n < cap;
}

static int send_status(int fd, int ok, const char *message)
{
    uint8_t status = ok ? 0 : 1;
    uint32_t len = (uint32_t)strlen(message);
    if (send_all(fd, &status, 1) < 0)
        return -1;
    if (send_u32(fd, len) < 0)
        return -1;
    return send_all(fd, message, len);
}

static int recv_name(int fd, char name[MAX_NAME + 1])
{
    uint32_t len;
    if (recv_u32(fd, &len) < 0 || len == 0 || len > MAX_NAME)
        return -1;
    if (recv_all(fd, name, len) < 0)
        return -1;
    if (memchr(name, '\0', len) != NULL)
        return -1;
    name[len] = '\0';
    return valid_name(name) ? 0 : -1;
}

static int handle_upload(int fd)
{
    char name[MAX_NAME + 1];
    uint64_t size;

    if (recv_name(fd, name) < 0 || recv_u64(fd, &size) < 0) {
        send_status(fd, 0, "bad upload header");
        return -1;
    }
    if (size > MAX_FILE) {
        send_status(fd, 0, "file too large");
        return -1; /* the client is still sending bytes: close to resync */
    }

    char path[PATH_MAX];
    if (!make_path(path, sizeof path, name)) {
        send_status(fd, 0, "path too long");
        return -1;
    }

    char tmp[PATH_MAX];
    if (snprintf(tmp, sizeof tmp, "%s/.uploadXXXXXX", STORAGE) >= (int)sizeof tmp) {
        send_status(fd, 0, "path too long");
        return -1;
    }
    int out = mkstemp(tmp);
    if (out < 0) {
        perror("mkstemp");
        send_status(fd, 0, "cannot create temporary file");
        return -1;
    }

    char buf[CHUNK];
    uint64_t left = size;
    while (left > 0) {
        size_t want = left < sizeof buf ? (size_t)left : sizeof buf;
        if (recv_all(fd, buf, want) < 0 || write_all(out, buf, want) < 0) {
            perror("upload receive/write");
            close(out);
            unlink(tmp);
            send_status(fd, 0, "upload failed");
            return -1;
        }
        left -= want;
    }

    if (close(out) < 0) {
        perror("close upload");
        unlink(tmp);
        send_status(fd, 0, "close failed");
        return -1;
    }
    if (rename(tmp, path) < 0) {
        perror("rename");
        unlink(tmp);
        send_status(fd, 0, "cannot store file");
        return -1;
    }

    char message[512];
    snprintf(message, sizeof message, "stored %s (%llu bytes)", name,
             (unsigned long long)size);
    printf("%s\n", message);
    fflush(stdout);
    return send_status(fd, 1, message);
}

static int handle_download(int fd)
{
    char name[MAX_NAME + 1];
    if (recv_name(fd, name) < 0) {
        send_status(fd, 0, "bad file name");
        return -1;
    }

    char path[PATH_MAX];
    if (!make_path(path, sizeof path, name)) {
        send_status(fd, 0, "path too long");
        return -1;
    }

    int in = open(path, O_RDONLY | O_NOFOLLOW | O_NONBLOCK);
    if (in < 0) {
        return send_status(fd, 0, "file not found or not accessible");
    }

    struct stat st;
    if (fstat(in, &st) < 0 || !S_ISREG(st.st_mode)) {
        send_status(fd, 0, "not a regular file");
        close(in);
        return 0;
    }

    char message[512];
    snprintf(message, sizeof message, "sending %s (%lld bytes)", name,
             (long long)st.st_size);
    if (send_status(fd, 1, message) < 0 ||
        send_u64(fd, (uint64_t)st.st_size) < 0) {
        close(in);
        return -1;
    }

    char buf[CHUNK];
    for (uint64_t left = (uint64_t)st.st_size; left > 0;) {
        size_t chunk = left < sizeof buf ? (size_t)left : sizeof buf;
        if (read_exact(in, buf, chunk) < 0 || send_all(fd, buf, chunk) < 0) {
            close(in);
            return -1;
        }
        left -= chunk;
    }

    close(in);
    printf("sent %s\n", name);
    fflush(stdout);
    return 0;
}

static void serve_client(int fd)
{
    for (;;) {
        char command[64];
        int r = recv_line(fd, command, sizeof command);
        if (r == 0)
            return;
        if (r < 0) {
            if (r == -2)
                send_status(fd, 0, "command too long");
            return;
        }

        if (strcmp(command, "UPLOAD") == 0) {
            if (handle_upload(fd) < 0)
                return;
        } else if (strcmp(command, "DOWNLOAD") == 0) {
            if (handle_download(fd) < 0)
                return;
        } else if (strcmp(command, "EXIT") == 0) {
            return;
        } else {
            if (send_status(fd, 0, "unknown command") < 0)
                return;
        }
    }
}

int main(void)
{
    if (mkdir(STORAGE, 0700) < 0 && errno != EEXIST) {
        perror("mkdir " STORAGE);
        return EXIT_FAILURE;
    }

    struct stat storage;
    if (lstat(STORAGE, &storage) < 0 || !S_ISDIR(storage.st_mode)) {
        fprintf(stderr, "%s must be a real directory\n", STORAGE);
        return EXIT_FAILURE;
    }
    int listener = socket(AF_INET, SOCK_STREAM, 0);
    if (listener < 0) {
        perror("socket");
        return EXIT_FAILURE;
    }

    int one = 1;
    if (setsockopt(listener, SOL_SOCKET, SO_REUSEADDR, &one, sizeof one) < 0) {
        perror("setsockopt");
        close(listener);
        return EXIT_FAILURE;
    }

    struct sockaddr_in addr;
    memset(&addr, 0, sizeof addr);
    addr.sin_family = AF_INET;
    addr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    addr.sin_port = htons(PORT);

    if (bind(listener, (struct sockaddr *)&addr, sizeof addr) < 0) {
        perror("bind");
        close(listener);
        return EXIT_FAILURE;
    }
    if (listen(listener, 5) < 0) {
        perror("listen");
        close(listener);
        return EXIT_FAILURE;
    }

    printf("File server listening on port %d, storage '%s'\n", PORT, STORAGE);
    fflush(stdout);

    for (;;) {
        int client;
        do {
            client = accept(listener, NULL, NULL);
        } while (client < 0 && errno == EINTR);
        if (client < 0) {
            perror("accept");
            continue;
        }

        printf("Client connected\n");
        fflush(stdout);
        serve_client(client);
        close(client);
        printf("Client disconnected; waiting for a new client\n");
        fflush(stdout);
    }
}
