#ifndef NET_HELPERS_H
#define NET_HELPERS_H

#include <errno.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

/* TCP recv may return fewer bytes than requested, or fail with EINTR. */
static inline int recv_all(int fd, void *buf, size_t len)
{
    char *p = (char *)buf;
    size_t done = 0;
    while (done < len) {
        ssize_t n = recv(fd, p + done, len - done, 0);
        if (n < 0 && errno == EINTR)
            continue;
        if (n <= 0)
            return -1; /* EOF in the middle of a frame is an error */
        done += (size_t)n;
    }
    return 0;
}

/* TCP send may accept fewer bytes than requested. */
static inline int send_all(int fd, const void *buf, size_t len)
{
    const char *p = (const char *)buf;
    while (len > 0) {
        ssize_t n = send(fd, p, len, MSG_NOSIGNAL);
        if (n < 0 && errno == EINTR)
            continue;
        if (n <= 0)
            return -1;
        p += (size_t)n;
        len -= (size_t)n;
    }
    return 0;
}

static inline int send_line(int fd, const char *line)
{
    if (send_all(fd, line, strlen(line)) < 0)
        return -1;
    return send_all(fd, "\n", 1);
}

/* Explicit big-endian encoding avoids host byte-order and padding issues. */
static inline int send_u32(int fd, uint32_t value)
{
    unsigned char b[4] = {
        (unsigned char)(value >> 24),
        (unsigned char)(value >> 16),
        (unsigned char)(value >> 8),
        (unsigned char)value
    };
    return send_all(fd, b, sizeof b);
}

static inline int recv_u32(int fd, uint32_t *value)
{
    unsigned char b[4];
    if (recv_all(fd, b, sizeof b) < 0)
        return -1;
    *value = ((uint32_t)b[0] << 24) | ((uint32_t)b[1] << 16) |
             ((uint32_t)b[2] << 8) | (uint32_t)b[3];
    return 0;
}

static inline int send_u64(int fd, uint64_t value)
{
    unsigned char b[8];
    for (int i = 0; i < 8; ++i)
        b[i] = (unsigned char)(value >> (56 - 8 * i));
    return send_all(fd, b, sizeof b);
}

static inline int recv_u64(int fd, uint64_t *value)
{
    unsigned char b[8];
    if (recv_all(fd, b, sizeof b) < 0)
        return -1;
    uint64_t v = 0;
    for (int i = 0; i < 8; ++i)
        v = (v << 8) | b[i];
    *value = v;
    return 0;
}

/*
 * Read one newline-delimited line. Returns:
 *   1  a line was read (CR before LF is removed)
 *   0  clean EOF before any byte
 *  -1  error or EOF in the middle of a line
 *  -2  line too long (the rest of that line has been drained)
 */
static inline int recv_line(int fd, char *out, size_t cap)
{
    size_t n = 0;
    for (;;) {
        char ch;
        ssize_t r = recv(fd, &ch, 1, 0);
        if (r == 0)
            return n == 0 ? 0 : -1;
        if (r < 0) {
            if (errno == EINTR)
                continue;
            return -1;
        }

        if (ch == '\n') {
            if (n > 0 && out[n - 1] == '\r')
                --n;
            out[n] = '\0';
            return 1;
        }

        if (n + 1 >= cap) {
            /* Discard the remainder so the next command starts cleanly. */
            for (;;) {
                r = recv(fd, &ch, 1, 0);
                if (r == 0 || ch == '\n')
                    return -2;
                if (r < 0 && errno != EINTR)
                    return -1;
            }
        }
        out[n++] = ch;
    }
}

#endif
