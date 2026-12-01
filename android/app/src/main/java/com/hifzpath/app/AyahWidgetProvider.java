package com.hifzpath.app;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.view.View;
import android.widget.RemoteViews;

import org.json.JSONObject;

/** The home-screen widget: one ayah, why it was chosen, and its meaning. Tapping it opens the app on that ayah. */
public class AyahWidgetProvider extends AppWidgetProvider {

    static void updateAll(Context ctx) {
        AppWidgetManager mgr = AppWidgetManager.getInstance(ctx);
        int[] ids = mgr.getAppWidgetIds(new ComponentName(ctx, AyahWidgetProvider.class));
        for (int id : ids) mgr.updateAppWidget(id, build(ctx));
    }

    @Override
    public void onUpdate(Context ctx, AppWidgetManager mgr, int[] ids) {
        for (int id : ids) mgr.updateAppWidget(id, build(ctx));
    }

    static RemoteViews build(Context ctx) {
        RemoteViews v = new RemoteViews(ctx.getPackageName(), R.layout.widget_ayah);
        String raw = ctx.getSharedPreferences(HifzWidgetPlugin.PREFS, Context.MODE_PRIVATE).getString(HifzWidgetPlugin.KEY, null);
        try {
            if (raw == null) throw new Exception("no data yet");
            JSONObject d = new JSONObject(raw);
            v.setTextViewText(R.id.w_title, d.optString("title", ctx.getString(R.string.widget_title)));
            v.setTextViewText(R.id.w_reason, d.optString("reason", ""));
            v.setTextViewText(R.id.w_arabic, d.optString("arabic", ""));
            v.setTextViewText(R.id.w_name, d.optString("name", ""));
            String meaning = d.optString("meaning", "");
            v.setTextViewText(R.id.w_meaning, meaning);
            v.setViewVisibility(R.id.w_meaning, meaning.isEmpty() ? View.GONE : View.VISIBLE);
            v.setViewVisibility(R.id.w_reason, View.VISIBLE);
        } catch (Exception e) {
            // first install, before the app has been opened
            v.setTextViewText(R.id.w_title, ctx.getString(R.string.widget_title));
            v.setTextViewText(R.id.w_arabic, ctx.getString(R.string.widget_empty_arabic));
            v.setTextViewText(R.id.w_name, "");
            v.setTextViewText(R.id.w_meaning, ctx.getString(R.string.widget_empty));
            v.setViewVisibility(R.id.w_reason, View.GONE);
            v.setViewVisibility(R.id.w_meaning, View.VISIBLE);
        }
        Intent open = new Intent(ctx, MainActivity.class);
        open.setAction(MainActivity.ACTION_OPEN_AYAH);
        open.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        PendingIntent pi = PendingIntent.getActivity(ctx, 0, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        v.setOnClickPendingIntent(R.id.w_root, pi);
        return v;
    }
}
