"""Send the daily "new card is live" reminder to everyone who turned on notifications.

Secrets come from environment variables (never commit them):
  VAPID_PRIVATE  base64url private key that matches the public key in index.html
  PUSH_SECRET    key that lets the push_list / push_drop functions in Supabase answer
Usage: VAPID_PRIVATE=... PUSH_SECRET=... python3 send_push.py [--dry-run]
Needs: pip install pywebpush --break-system-packages
"""
import json, os, sys, urllib.request
from pywebpush import webpush, WebPushException

SB = 'https://ndgjzdgwimwnrbebqwhe.supabase.co/rest/v1/rpc/'
KEY = 'sb_publishable_uze4PP_wzNp41YPL5Sizcw_rBV6MZld'


def rpc(fn, body):
    req = urllib.request.Request(SB + fn, data=json.dumps(body).encode(), method='POST', headers={
        'apikey': KEY, 'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as r:
        txt = r.read().decode()
        return json.loads(txt) if txt else None


def main():
    dry = '--dry-run' in sys.argv
    secret, vapid = os.environ['PUSH_SECRET'], os.environ['VAPID_PRIVATE']
    title = os.environ.get('PUSH_TITLE', "🔔 Today's Ropebreak card is live")
    body = os.environ.get('PUSH_BODY', '7 new questions. Keep your streak alive!')
    subs = rpc('push_list', {'k': secret}) or []
    payload = json.dumps({'title': title, 'body': body, 'url': '/?source=push'})
    sent = gone = failed = 0
    for s in subs:
        if dry:
            continue
        try:
            webpush({'endpoint': s['endpoint'], 'keys': {'p256dh': s['p256dh'], 'auth': s['auth']}},
                    payload, vapid_private_key=vapid,
                    vapid_claims={'sub': 'mailto:ropebreakio@gmail.com'}, ttl=6 * 3600)
            sent += 1
        except WebPushException as e:
            code = e.response.status_code if e.response is not None else None
            if code in (404, 410):  # the browser dropped this subscription
                rpc('push_drop', {'k': secret, 'e': s['endpoint']})
                gone += 1
            else:
                failed += 1
                print('failed', code, str(e)[:200])
        except Exception as e:
            failed += 1
            print('failed', str(e)[:200])
    print(f'subscribers={len(subs)} sent={sent} removed_expired={gone} failed={failed}' + (' (dry run)' if dry else ''))


if __name__ == '__main__':
    main()
