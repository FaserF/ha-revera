/* Home Assistant Companion extension for official Revera Android / Android TV apps. */
(function () {
  'use strict';

  function pushAndPoll(statePayload) {
    var webhookUrl = String(myspoti.settings.get('webhook_url') || '').trim();
    if (!webhookUrl || webhookUrl.indexOf('https://') !== 0) return;

    var resp = myspoti.http.post(webhookUrl, statePayload, { timeout: 8000 });
    if (!resp || !resp.ok) return;
    var body = null;
    try { body = resp.json(); } catch (_e) { return; }
    var cmds = (body && body.commands) || [];
    for (var i = 0; i < cmds.length; i++) {
      var c = cmds[i];
      if (!c || !c.action) continue;
      if (c.action === 'play') myspoti.player.play();
      else if (c.action === 'pause') myspoti.player.pause();
      else if (c.action === 'next') myspoti.player.next();
      else if (c.action === 'previous') myspoti.player.previous();
      else if (c.action === 'seek' && typeof c.position_ms === 'number') myspoti.player.seek(c.position_ms);
    }
  }

  myspoti.on('track', function (track) {
    myspoti.storage.set('last_track', track ? track.uri : null);
    pushAndPoll({ state: 'playing', track: track });
  });

  myspoti.on('playback', function (ev) {
    var mappedState = ev.type === 'pause' ? 'paused' : (ev.type === 'end' ? 'idle' : 'playing');
    pushAndPoll({
      playback: {
        state: mappedState,
        track: ev.track || null,
        position_ms: ev.positionMs || 0,
        duration_ms: ev.durationMs || 0,
        shuffle: Boolean(ev.shuffle)
      }
    });
  });
})();
