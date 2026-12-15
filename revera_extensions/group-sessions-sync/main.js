/* Collaborative Group Sessions playlist sync extension. */
(function () {
  'use strict';

  myspoti.on('track', function (track) {
    if (!myspoti.settings.get('enabled')) return;
    var targetUri = String(myspoti.settings.get('playlist_uri') || '').trim();
    if (!targetUri || !track || !track.uri) return;

    var seen = myspoti.storage.get('synced_uris') || [];
    if (seen.indexOf(track.uri) >= 0) return;
    myspoti.spotify.playlists.add(targetUri, [track.uri]);
    seen.push(track.uri);
    myspoti.storage.set('synced_uris', seen.slice(-100));
  });
})();
