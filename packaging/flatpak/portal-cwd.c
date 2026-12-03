/* SPDX-FileCopyrightText: 2026 Stefan Palan, Jürgen Fleiß
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

#include <dlfcn.h>
#include <errno.h>
#include <limits.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

static bool is_portal_path(const char *path)
{
    const char prefix[] = "/run/flatpak/doc/";
    if (strncmp(path, prefix, sizeof(prefix) - 1) == 0)
        return true;

    const char *runtime = getenv("XDG_RUNTIME_DIR");
    if (runtime == NULL || runtime[0] != '/')
        return false;
    size_t length = strlen(runtime);
    return strncmp(path, runtime, length) == 0 && strncmp(path + length, "/doc/", 5) == 0;
}

static bool matches_cwd(const char *path, const struct stat *cwd)
{
    struct stat target;
    return stat(path, &target) == 0 && target.st_dev == cwd->st_dev && target.st_ino == cwd->st_ino;
}

static bool recover_portal_cwd(char path[PATH_MAX])
{
    ssize_t length = readlink("/proc/self/cwd", path, PATH_MAX - 1);
    if (length <= 0 || length == PATH_MAX - 1)
        return false;
    path[length] = '\0';

    struct stat cwd;
    if (!is_portal_path(path) || stat(".", &cwd) != 0)
        return false;
    if (matches_cwd(path, &cwd))
        return true;

    /* FUSE may invalidate an entry above a cwd that remains usable. Accept a
     * cleaned path only when it still refers to the current directory. */
    const char marker[] = " (deleted)";
    const size_t marker_length = sizeof(marker) - 1;
    char *scan = path;
    while ((scan = strstr(scan, marker)) != NULL) {
        char *end = scan + marker_length;
        if (*end == '/' || *end == '\0')
            memmove(scan, end, strlen(end) + 1);
        else
            scan = end;
    }
    return matches_cwd(path, &cwd);
}

char *getcwd(char *buffer, size_t size)
{
    char *(*const libc_getcwd)(char *, size_t) = dlsym(RTLD_NEXT, "getcwd");
    if (libc_getcwd == NULL) {
        errno = ENOSYS;
        return NULL;
    }
    char *result = libc_getcwd(buffer, size);
    if (result != NULL || errno != ENOENT)
        return result;

    char path[PATH_MAX];
    if (!recover_portal_cwd(path)) {
        errno = ENOENT;
        return NULL;
    }
    size_t length = strlen(path) + 1;
    if ((buffer != NULL || size != 0) && length > size) {
        errno = ERANGE;
        return NULL;
    }
    if (buffer == NULL) {
        buffer = malloc(size == 0 ? length : size);
        if (buffer == NULL)
            return NULL;
    }
    return memcpy(buffer, path, length);
}
