# workspace ফোল্ডার থেকে চলে; রিপোর রুটের google-services*.json ফাইলগুলো থেকে প্যাকেজ মিলিয়ে Firebase পুশ যোগ করে
import glob, json, os, sys

pkg = json.load(open('config.json'))['app']['package']
g = c = None
for f in sorted(glob.glob('../google-services*.json')):
    d = json.load(open(f, encoding='utf-8'))
    m = next((x for x in d['client'] if x['client_info']['android_client_info']['package_name'] == pkg), None)
    if m:
        g, c = d, m
        break
if not c:
    print('::warning::কোনো google-services*.json ফাইলে %s নেই, পুশ ছাড়া বিল্ড হচ্ছে' % pkg); sys.exit(0)

def edit(path, pairs):
    s = open(path, encoding='utf-8').read()
    for old, new in pairs:
        if s.count(old) != 1:
            sys.exit('::error::fcm_patch: "%s" পাওয়া যায়নি (%s)' % (old, path))
        s = s.replace(old, new)
    open(path, 'w', encoding='utf-8').write(s)

method = '''
 String fcmToken;
 void sendToken(){if(fcmToken==null||!trusted)return;
  web.evaluateJavascript("if(!window.fcmT){window.fcmT=setInterval(function(){if(window.uaApi)uaApi('push_register',{token:'"+fcmToken+"',device:'android-apk'},true).then(function(j){if(j.status==='success')clearInterval(window.fcmT)})},5000)}",null);}
 String startUrl(){String l=getIntent().getStringExtra("link");return l!=null&&l.startsWith("https://")&&sameHost(l)?l:START;}
'''
init = '''if(com.google.firebase.FirebaseApp.getApps(this).isEmpty())com.google.firebase.FirebaseApp.initializeApp(this,new com.google.firebase.FirebaseOptions.Builder().setApplicationId("%s").setApiKey("%s").setProjectId("%s").setGcmSenderId("%s").build());
  com.google.firebase.messaging.FirebaseMessaging.getInstance().getToken().addOnSuccessListener(t->{fcmToken=t;sendToken();});
  ''' % (c['client_info']['mobilesdk_app_id'], c['api_key'][0]['current_key'],
         g['project_info']['project_id'], g['project_info']['project_number'])

java = 'app/src/main/java/%s/MainActivity.java' % pkg.replace('.', '/')
src = open(java, encoding='utf-8').read()
perm = 'android.permission.POST_NOTIFICATIONS'
head = 'String[] P=new String[]{'
new_head = head
if '"%s"' % perm not in src:
    new_head = head + '"%s"' % perm + ('' if head + '}' in src else ',')
edit(java, [
    ('public class MainActivity extends AppCompatActivity{', 'public class MainActivity extends AppCompatActivity{' + method),
    ('sw.setRefreshing(false);CookieManager.getInstance().flush();', 'sw.setRefreshing(false);CookieManager.getInstance().flush();sendToken();'),
    ('web.loadUrl(START);}});', 'web.loadUrl(startUrl());}});'),
    (head, init + new_head),
])
man = 'app/src/main/AndroidManifest.xml'
if perm not in open(man, encoding='utf-8').read():
    edit(man, [('<application ', '<uses-permission android:name="%s"/><application ' % perm)])
edit('app/build.gradle', [('dependencies {', "dependencies {\n    implementation 'com.google.firebase:firebase-messaging:24.0.0'")])
print('Firebase push added for ' + pkg)
