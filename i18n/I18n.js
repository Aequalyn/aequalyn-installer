// The installer's languages: English (the text in the QML itself) and the translations, each
// a catalog keyed by the English text. A string missing from a catalog shows in English, so a
// new string never shows blank. %1, %2, ... stand for what is put in. Which languages there
// are, and the locale each installs, is Languages.js, written by strings.py.
.pragma library
.import "Languages.js" as L

var languages = L.languages;
var catalogs = L.catalogs;

// the system locale a language installs (install.toml [system] locale)
function localeFor(code) {
    for (var i = 0; i < languages.length; i++) if (languages[i].code === code) return languages[i].locale;
    return "en_US.UTF-8";
}

// "ro_RO.UTF-8", "fr_BE.UTF-8", "nl" -> its language, English for anything else. Both of
// Norway's written languages are "no" here.
function fromLocale(loc) {
    var code = String(loc || "").toLowerCase().split(/[_.@-]/)[0];
    if (code === "nb" || code === "nn") code = "no";
    return code === "en" || catalogs[code] ? code : "en";
}

// the text in each language: to size a box once for all of them
function every(text) { return languages.map(function (l) { return tr(l.code, text); }); }

function tr(lang, text, args) {
    var cat = catalogs[lang];
    var s = (cat && cat[text]) || text;
    if (args)
        for (var i = 0; i < args.length; i++)
            s = s.split("%" + (i + 1)).join(String(args[i]));
    return s;
}
