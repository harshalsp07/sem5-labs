#include <signal.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

static volatile sig_atomic_t paused;
static volatile sig_atomic_t stopping;

static void handler(int sig)
{
    if (sig == SIGUSR1) {
        paused = 1;
    } else if (sig == SIGUSR2) {
        paused = 0;
    } else if (sig == SIGTERM) {
        stopping = 1;
    } else if (sig == SIGINT) {
        /* write() is async-signal-safe; printf() is not. */
        static const char warning[] = "SIGINT: continuing\n";
        int saved = errno;
        (void)write(STDERR_FILENO, warning, sizeof warning - 1);
        errno = saved;
    }
}

static int install(int sig, void (*fn)(int))
{
#ifdef USE_SIGNAL
    return signal(sig, fn) == SIG_ERR ? -1 : 0;
#else
    struct sigaction sa;
    sa.sa_handler = fn;
    sigemptyset(&sa.sa_mask);
    sa.sa_flags = 0;  /* let sleep() return so the loop can react promptly */
    return sigaction(sig, &sa, NULL);
#endif
}

int main(void)
{
    if (install(SIGUSR1, handler) < 0 ||
        install(SIGUSR2, handler) < 0 ||
        install(SIGINT, handler) < 0 ||
        install(SIGTERM, handler) < 0) {
        perror("install signal handler");
        return EXIT_FAILURE;
    }

    printf("Program started\nPID: %ld\n", (long)getpid());
    fflush(stdout);

    while (!stopping) {
        printf("State: %s\n", paused ? "PAUSED" : "RUNNING");
        fflush(stdout);
        sleep(1);  /* may return early when a signal arrives */
    }

    printf("Terminating gracefully...\nProgram exited\n");
    return EXIT_SUCCESS;
}
