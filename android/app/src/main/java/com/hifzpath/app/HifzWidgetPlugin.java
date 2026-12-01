package com.hifzpath.app;

import android.content.Context;

import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

/**
 * Receives the "Ayah for you" from the web app (window.Capacitor.Plugins.HifzWidget.update({data}))
 * and refreshes the home-screen widget with it.
 */
@CapacitorPlugin(name = "HifzWidget")
public class HifzWidgetPlugin extends Plugin {
    static final String PREFS = "hifz_widget";
    static final String KEY = "data";

    @PluginMethod
    public void update(PluginCall call) {
        String data = call.getString("data");
        if (data == null) {
            call.reject("data is required");
            return;
        }
        Context ctx = getContext();
        ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putString(KEY, data).apply();
        AyahWidgetProvider.updateAll(ctx);
        call.resolve();
    }
}
