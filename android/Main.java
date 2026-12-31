package com.webtoolsdotcom.rising;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.os.Bundle;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import org.json.JSONArray;

import java.io.IOException;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.net.InterfaceAddress;
import java.net.NetworkInterface;
import java.net.SocketTimeoutException;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/** A window for index.html. The page keeps its data on the phone; links to news open in the phone's browser. */
public class Main extends Activity {
    private WebView web;

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        web = new WebView(this);
        web.setBackgroundColor(Color.BLACK);
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setDomStorageEnabled(true);
        web.addJavascriptInterface(this, "Phone");  // the only page ever loaded here is our own index.html
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                String s = r.getUrl().getScheme();
                if ("https".equals(s) || "http".equals(s)) {
                    try {
                        startActivity(new Intent(Intent.ACTION_VIEW, r.getUrl()));
                    } catch (android.content.ActivityNotFoundException e) {
                        // no browser on this phone: stay where we are
                    }
                }
                return true;
            }
        });
        setContentView(web);
        web.loadUrl("file:///android_asset/index.html");
    }

    /** Find computers running Rising: one small packet to everyone on each network this phone is on, answers for 2.5 seconds. */
    @JavascriptInterface
    public void find() {
        new Thread(() -> {
            JSONArray out = new JSONArray();
            try (DatagramSocket s = new DatagramSocket()) {
                s.setBroadcast(true);
                byte[] q = "rising?".getBytes("UTF-8");
                List<InetAddress> to = new ArrayList<>();
                for (NetworkInterface n : Collections.list(NetworkInterface.getNetworkInterfaces()))
                    if (n.isUp() && !n.isLoopback())
                        for (InterfaceAddress a : n.getInterfaceAddresses())
                            if (a.getBroadcast() != null) to.add(a.getBroadcast());
                Set<String> seen = new HashSet<>();
                long end = System.currentTimeMillis() + 2500;
                for (int round = 0; System.currentTimeMillis() < end; round++) {
                    if (round < 3)  // a packet can get lost: ask three times
                        for (InetAddress a : to)
                            try { s.send(new DatagramPacket(q, q.length, a, 8765)); } catch (IOException e) { /* this network can't: try the others */ }
                    s.setSoTimeout(round < 2 ? 400 : (int) Math.max(1, end - System.currentTimeMillis()));
                    try {
                        while (true) {
                            DatagramPacket p = new DatagramPacket(new byte[64], 64);
                            s.receive(p);
                            String x = new String(p.getData(), 0, p.getLength(), "UTF-8"), ip = p.getAddress().getHostAddress();
                            if (x.startsWith("rising!") && seen.add(ip)) out.put(new JSONArray().put(ip + ":8765").put(x.substring(7)));
                        }
                    } catch (SocketTimeoutException e) { /* ask again, or done */ }
                }
            } catch (IOException e) { /* no network: nothing found */ }
            runOnUiThread(() -> web.evaluateJavascript("found && found(" + out + ")", null));
        }).start();
    }

    @Override
    public void onBackPressed() {
        web.evaluateJavascript("back()", r -> { if (!"true".equals(r)) finish(); });
    }
}
