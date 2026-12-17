/* HubAPI: the hub app's one way of talking to its server.
 *
 * The transport belongs in one place: a request either reaches the hub and
 * resolves with {ok, status, data}: data parsed as JSON when it parses,
 * left as text when it does not: or it never reaches the hub and rejects.
 * Call sites decide what a refusal means; this file only makes sure they
 * all see the same shape.
 */
(function () {
  'use strict';

  function parse(response) {
    return response.text().then(body => {
      let data = body;
      try { data = JSON.parse(body); } catch (err) { /* text stays text */ }
      return { ok: response.ok, status: response.status, data: data };
    });
  }

  /** One request. Resolves {ok, status, data} for ANY HTTP answer, including
   *  refusals; rejects only when the hub could not be reached at all. */
  function request(method, path, body) {
    const init = { method: method, cache: 'no-store' };
    if (body !== undefined) {
      init.headers = { 'Content-Type': 'application/json' };
      init.body = JSON.stringify(body);
    }
    return fetch(path, init).then(parse);
  }

  /** Read JSON, or null on any failure at all: for callers whose only
   *  question is "is there data". */
  function get(path) {
    return request('GET', path).then(
      res => (res.ok && res.data && typeof res.data === 'object' ? res.data : null),
      () => null);
  }

  /** Read a body as text; rejects on HTTP errors too: for the one caller
   *  (the case script) that re-executes what it fetched. */
  function text(path) {
    return fetch(path, { cache: 'no-store' })
      .then(r => (r.ok ? r.text() : Promise.reject(new Error('HTTP ' + r.status))));
  }

  function send(method, path, body) {
    return request(method, path, body === undefined ? {} : body);
  }


  window.HubAPI = { get: get, text: text, send: send };
})();
