
#ifndef FAKEVIM_EXPORT_H
#define FAKEVIM_EXPORT_H

#ifdef FAKEVIM_STATIC_DEFINE
#  define FAKEVIM_EXPORT
#  define FAKEVIM_NO_EXPORT
#else
#  ifndef FAKEVIM_EXPORT
#    ifdef fakevim_EXPORTS
        /* We are building this library */
#      define FAKEVIM_EXPORT __declspec(dllexport)
#    else
        /* We are using this library */
#      define FAKEVIM_EXPORT __declspec(dllimport)
#    endif
#  endif

#  ifndef FAKEVIM_NO_EXPORT
#    define FAKEVIM_NO_EXPORT 
#  endif
#endif

#ifndef FAKEVIM_DEPRECATED
#  define FAKEVIM_DEPRECATED __declspec(deprecated)
#endif

#ifndef FAKEVIM_DEPRECATED_EXPORT
#  define FAKEVIM_DEPRECATED_EXPORT FAKEVIM_EXPORT FAKEVIM_DEPRECATED
#endif

#ifndef FAKEVIM_DEPRECATED_NO_EXPORT
#  define FAKEVIM_DEPRECATED_NO_EXPORT FAKEVIM_NO_EXPORT FAKEVIM_DEPRECATED
#endif

/* NOLINTNEXTLINE(readability-avoid-unconditional-preprocessor-if) */
#if 0 /* DEFINE_NO_DEPRECATED */
#  ifndef FAKEVIM_NO_DEPRECATED
#    define FAKEVIM_NO_DEPRECATED
#  endif
#endif

#endif /* FAKEVIM_EXPORT_H */
