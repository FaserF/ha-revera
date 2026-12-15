/* Optional youtube-music-cli bridge fallback for Revera Media Hub. */
(function () {
  'use strict';

  myspoti.provide('audio-source', function (track) {
    var bin = String(myspoti.settings.get('cli_bin') || 'youtube-music-cli');
    var query = [track.artist || '', track.title || ''].join(' ').trim();
    if (!query) return null;
    try {
      var res = myspoti.cliBridge.exec(bin, ['--json', '--search', query]);
      if (!res || res.returncode !== 0 || !res.stdout) return null;
      var parsed = JSON.parse(res.stdout);
      if (parsed && parsed.url) {
        return { url: parsed.url, mimeType: parsed.mimeType || 'audio/mp4', source: 'youtube-music-cli' };
      }
    } catch (_e) {
      return null;
    }
    return null;
  });
})();
