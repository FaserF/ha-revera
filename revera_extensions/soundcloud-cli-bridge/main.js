/* Optional soundcloud-cli bridge fallback for Revera Media Hub. */
(function () {
  'use strict';

  myspoti.provide('audio-source', function (track) {
    var bin = String(myspoti.settings.get('cli_bin') || 'soundcloud-cli');
    var query = [track.artist || '', track.title || ''].join(' ').trim();
    if (!query) return null;
    try {
      var res = myspoti.cliBridge.exec(bin, ['--json', query]);
      if (!res || res.returncode !== 0 || !res.stdout) return null;
      var parsed = JSON.parse(res.stdout);
      if (parsed && parsed.url) {
        return { url: parsed.url, mimeType: parsed.mimeType || 'audio/mpeg', source: 'soundcloud-cli' };
      }
    } catch (_e) {
      return null;
    }
    return null;
  });
})();
