#ifndef IO_HELPERS_H
#define IO_HELPERS_H

#include <errno.h>
#include <stddef.h>
#include <unistd.h>

/* Retry a read only when it was interrupted by a signal. */
static inline ssize_t read_retry(int fd, void *buf, size_t len)
{
    ssize_t n;
    do {
        n = read(fd, buf, len);
    } while (n < 0 && errno == EINTR);
    return n;
}

/* write() may write fewer bytes than requested, so keep going. */
static inline int write_all(int fd, const void *buf, size_t len)
{
    const char *p = (const char *)buf;
    while (len > 0) {
        ssize_t n = write(fd, p, len);
        if (n < 0 && errno == EINTR)
            continue;
        if (n <= 0) {
            if (n == 0)
                errno = EIO;
            return -1;
        }
        p += (size_t)n;
        len -= (size_t)n;
    }
    return 0;
}

/* Read exactly len bytes. Early EOF is an error for a framed message. */
static inline int read_exact(int fd, void *buf, size_t len)
{
    char *p = (char *)buf;
    size_t done = 0;
    while (done < len) {
        ssize_t n = read_retry(fd, p + done, len - done);
        if (n < 0)
            return -1;
        if (n == 0) {
            errno = EIO;
            return -1;
        }
        done += (size_t)n;
    }
    return 0;
}

#endif
