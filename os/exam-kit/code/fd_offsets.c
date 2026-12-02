#include <fcntl.h>
#include <stdio.h>
#include <unistd.h>

/* Test with a regular file beginning ABC. dup shares offset; open does not. */
static int print_byte(int fd)
{
    char ch;
    ssize_t n = read(fd, &ch, 1);
    if (n < 0) { perror("read"); return -1; }
    if (n == 0) { puts("EOF"); return -1; }
    printf("%c\n", ch);
    return 0;
}

int main(int argc, char **argv)
{
    if (argc != 2) {
        fprintf(stderr, "Usage: %s file\n", argv[0]);
        return 1;
    }
    int a = open(argv[1], O_RDONLY);
    if (a < 0) { perror("open"); return 1; }
    int b = dup(a);
    int c = open(argv[1], O_RDONLY);
    int rc = 1;
    if (b < 0 || c < 0)
        fputs("dup or second open failed\n", stderr);
    else if (print_byte(a) == 0 && print_byte(b) == 0 && print_byte(c) == 0)
        rc = 0;
    if (c >= 0) close(c);
    if (b >= 0) close(b);
    close(a);
    return rc;
}
