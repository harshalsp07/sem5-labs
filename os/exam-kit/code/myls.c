#include <dirent.h>
#include <errno.h>
#include <grp.h>
#include <pwd.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

static void mode_to_string(mode_t mode, char s[11])
{
    if (S_ISDIR(mode)) s[0] = 'd';
    else if (S_ISLNK(mode)) s[0] = 'l';
    else if (S_ISCHR(mode)) s[0] = 'c';
    else if (S_ISBLK(mode)) s[0] = 'b';
    else if (S_ISFIFO(mode)) s[0] = 'p';
    else if (S_ISSOCK(mode)) s[0] = 's';
    else s[0] = '-';

    s[1] = (mode & S_IRUSR) ? 'r' : '-';
    s[2] = (mode & S_IWUSR) ? 'w' : '-';
    s[3] = (mode & S_ISUID) ? ((mode & S_IXUSR) ? 's' : 'S')
                            : ((mode & S_IXUSR) ? 'x' : '-');
    s[4] = (mode & S_IRGRP) ? 'r' : '-';
    s[5] = (mode & S_IWGRP) ? 'w' : '-';
    s[6] = (mode & S_ISGID) ? ((mode & S_IXGRP) ? 's' : 'S')
                            : ((mode & S_IXGRP) ? 'x' : '-');
    s[7] = (mode & S_IROTH) ? 'r' : '-';
    s[8] = (mode & S_IWOTH) ? 'w' : '-';
    s[9] = (mode & S_ISVTX) ? ((mode & S_IXOTH) ? 't' : 'T')
                            : ((mode & S_IXOTH) ? 'x' : '-');
    s[10] = '\0';
}

int main(int argc, char *argv[])
{
    const char *dir = argc > 1 ? argv[1] : ".";

    DIR *dp = opendir(dir);
    if (!dp) {
        perror(dir);
        return EXIT_FAILURE;
    }

    int count = 0;
    long long total = 0;
    struct dirent *e;

    for (;;) {
        errno = 0;
        e = readdir(dp);
        if (!e) {
            if (errno != 0) {
                perror("readdir");
                closedir(dp);
                return EXIT_FAILURE;
            }
            break;
        }
        if (e->d_name[0] == '.')
            continue;

        char path[4096];
        int n = snprintf(path, sizeof path, "%s/%s", dir, e->d_name);
        if (n < 0 || (size_t)n >= sizeof path) {
            fprintf(stderr, "%s/%s: path too long\n", dir, e->d_name);
            continue;
        }

        struct stat st;
        if (lstat(path, &st) < 0) {
            perror(path);
            continue;
        }

        char perms[11];
        mode_to_string(st.st_mode, perms);

        struct passwd *pw = getpwuid(st.st_uid);
        struct group *gr = getgrgid(st.st_gid);
        char owner[64], group[64];
        if (pw)
            snprintf(owner, sizeof owner, "%s", pw->pw_name);
        else
            snprintf(owner, sizeof owner, "%u", (unsigned)st.st_uid);
        if (gr)
            snprintf(group, sizeof group, "%s", gr->gr_name);
        else
            snprintf(group, sizeof group, "%u", (unsigned)st.st_gid);

        printf("%8lu %s %2lu %-8s %-8s %8lld %s",
               (unsigned long)st.st_ino, perms,
               (unsigned long)st.st_nlink, owner, group,
               (long long)st.st_size, e->d_name);

        if (S_ISLNK(st.st_mode)) {
            char target[4096];
            ssize_t len = readlink(path, target, sizeof target - 1);
            if (len >= 0) {
                target[len] = '\0';
                printf(" -> %s", target);
            } else {
                perror("readlink");
            }
        }
        putchar('\n');

        ++count;
        total += (long long)st.st_size;
    }

    if (closedir(dp) < 0) {
        perror("closedir");
        return EXIT_FAILURE;
    }

    printf("%d entries, %lld bytes in total\n", count, total);
    return EXIT_SUCCESS;
}
