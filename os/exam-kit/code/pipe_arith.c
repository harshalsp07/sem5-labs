#include <stdio.h>
#include <stdlib.h>
#include <sys/wait.h>
#include <unistd.h>

#include "io_helpers.h"

typedef struct {
    long long a;
    long long b;
} Request;

typedef struct {
    long long sum;
    long long difference;
    long long product;
} Response;

static void wait_for(pid_t pid)
{
    for (;;) {
        if (waitpid(pid, NULL, 0) >= 0)
            return;
        if (errno != EINTR)
            return;
    }
}

int main(void)
{
    int to_child[2], to_parent[2];
    if (pipe(to_child) < 0 || pipe(to_parent) < 0) {
        perror("pipe");
        return EXIT_FAILURE;
    }

    pid_t pid = fork();
    if (pid < 0) {
        perror("fork");
        return EXIT_FAILURE;
    }

    if (pid == 0) {
        /* Child: only read requests and write responses. */
        close(to_child[1]);
        close(to_parent[0]);

        Request req;
        if (read_exact(to_child[0], &req, sizeof req) < 0) {
            perror("child read");
            close(to_child[0]);
            close(to_parent[1]);
            _exit(EXIT_FAILURE);
        }
        close(to_child[0]);

        Response res;
        res.sum = req.a + req.b;
        res.difference = req.a - req.b;
        res.product = req.a * req.b;

        if (write_all(to_parent[1], &res, sizeof res) < 0) {
            perror("child write");
            close(to_parent[1]);
            _exit(EXIT_FAILURE);
        }
        close(to_parent[1]);
        _exit(EXIT_SUCCESS);
    }

    /* Parent: only write requests and read responses. */
    close(to_child[0]);
    close(to_parent[1]);

    char line[256];
    Request req;
    printf("Enter two integers: ");
    fflush(stdout);

    if (!fgets(line, sizeof line, stdin)) {
        close(to_child[1]);
        close(to_parent[0]);
        wait_for(pid);
        return EXIT_FAILURE;
    }

    char extra;
    if (sscanf(line, "%lld %lld %c", &req.a, &req.b, &extra) != 2) {
        fprintf(stderr, "Invalid input\n");
        close(to_child[1]);
        close(to_parent[0]);
        wait_for(pid);
        return EXIT_FAILURE;
    }

    if (write_all(to_child[1], &req, sizeof req) < 0) {
        perror("parent write");
        close(to_child[1]);
        close(to_parent[0]);
        wait_for(pid);
        return EXIT_FAILURE;
    }
    close(to_child[1]);

    Response res;
    if (read_exact(to_parent[0], &res, sizeof res) < 0) {
        perror("parent read");
        close(to_parent[0]);
        wait_for(pid);
        return EXIT_FAILURE;
    }
    close(to_parent[0]);

    printf("sum = %lld\n", res.sum);
    printf("difference = %lld\n", res.difference);
    printf("product = %lld\n", res.product);

    wait_for(pid);
    return EXIT_SUCCESS;
}
