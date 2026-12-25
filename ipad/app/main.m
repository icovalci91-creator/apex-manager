// L'app dell'iPad: accende SDL, accende Python, e gli fa eseguire main.py.
//
// Su iOS il ciclo dell'applicazione e' di UIKit, e SDL lo sa trattare: e'
// SDL_UIKitRunApp a partire per primo, e a chiamare il gioco quando l'app e'
// pronta. Da li' in poi e' lo stesso main.py di Windows e del Mac.
#import <Foundation/Foundation.h>
#include <Python/Python.h>

typedef int (*SDL_main_func)(int argc, char *argv[]);
extern int SDL_UIKitRunApp(int argc, char *argv[], SDL_main_func mainFunction);

static void fermo(PyStatus stato) {
    NSLog(@"Python non parte: %s: %s", stato.func ? stato.func : "?",
          stato.err_msg ? stato.err_msg : "?");
    exit(1);
}

static void aggiungi(PyConfig *c, NSString *percorso) {
    wchar_t *w = Py_DecodeLocale([percorso UTF8String], NULL);
    PyStatus s = PyWideStringList_Append(&c->module_search_paths, w);
    PyMem_RawFree(w);
    if (PyStatus_Exception(s)) fermo(s);
}

static int gioco(int argc, char *argv[]) {
    NSString *risorse = [[NSBundle mainBundle] resourcePath];
    NSString *app = [risorse stringByAppendingPathComponent:@"app"];
    NSString *lib = [NSString stringWithFormat:@"%@/python/lib/python%d.%d", risorse,
                     PY_MAJOR_VERSION, PY_MINOR_VERSION];

    PyPreConfig pre;
    PyPreConfig_InitIsolatedConfig(&pre);
    pre.utf8_mode = 1;
    PyStatus s = Py_PreInitialize(&pre);
    if (PyStatus_Exception(s)) fermo(s);

    PyConfig c;
    PyConfig_InitIsolatedConfig(&c);
    c.buffered_stdio = 0;
    c.write_bytecode = 0;            // l'app non e' scrivibile
    c.install_signal_handlers = 1;
    c.module_search_paths_set = 1;
    s = PyConfig_SetBytesString(&c, &c.home,
                                [[risorse stringByAppendingPathComponent:@"python"] UTF8String]);
    if (PyStatus_Exception(s)) fermo(s);
    aggiungi(&c, lib);
    aggiungi(&c, [lib stringByAppendingPathComponent:@"lib-dynload"]);
    aggiungi(&c, [lib stringByAppendingPathComponent:@"site-packages"]);
    aggiungi(&c, app);

    // sys.argv come da riga di comando: main.py e poi quello che c'era
    argv[0] = strdup([[app stringByAppendingPathComponent:@"main.py"] UTF8String]);
    c.parse_argv = 0;
    s = PyConfig_SetBytesArgv(&c, argc, argv);
    if (PyStatus_Exception(s)) fermo(s);
    s = Py_InitializeFromConfig(&c);
    PyConfig_Clear(&c);
    if (PyStatus_Exception(s)) fermo(s);

    // main.py si mostra da solo i suoi errori; qui arriva solo quello che lui
    // non ha potuto prendere
    int codice = PyRun_SimpleString(
        "import runpy, sys\n"
        "try:\n"
        "    runpy.run_path(sys.argv[0], run_name='__main__')\n"
        "except SystemExit as e:\n"
        "    print('uscita', e.code, flush=True)\n");
    return codice ? 1 : 0;
}

int main(int argc, char *argv[]) {
    @autoreleasepool {
        return SDL_UIKitRunApp(argc, argv, gioco);
    }
}
