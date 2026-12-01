package com.hifzpath.app;

import android.content.Intent;
import android.os.Bundle;

import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    static final String ACTION_OPEN_AYAH = "com.hifzpath.app.OPEN_AYAH";

    @Override
    public void onCreate(Bundle savedInstanceState) {
        registerPlugin(HifzWidgetPlugin.class);
        super.onCreate(savedInstanceState);
        handle(getIntent(), 2500);   // first launch: give the web app time to load
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        handle(intent, 0);
    }

    /** Opened from the widget: ask the web app to show the "Ayah for you" card. */
    private void handle(Intent intent, long delayMs) {
        if (intent == null || !ACTION_OPEN_AYAH.equals(intent.getAction()) || getBridge() == null) return;
        getBridge().getWebView().postDelayed(() ->
            getBridge().getWebView().evaluateJavascript("window.openWidgetAyah && window.openWidgetAyah()", null), delayMs);
    }
}
