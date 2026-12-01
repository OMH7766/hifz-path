package com.hifzpath.app;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

import android.content.Context;
import android.view.View;
import android.widget.FrameLayout;
import android.widget.TextView;

import androidx.test.core.app.ApplicationProvider;

import org.junit.Test;
import org.junit.runner.RunWith;
import org.robolectric.RobolectricTestRunner;
import org.robolectric.annotation.Config;

/** Builds the home-screen widget the way the launcher does and checks what it shows. */
@RunWith(RobolectricTestRunner.class)
@Config(sdk = 34)
public class AyahWidgetTest {

    private View render(Context ctx) {
        return AyahWidgetProvider.build(ctx).apply(ctx, new FrameLayout(ctx));
    }

    private String text(View root, int id) {
        return ((TextView) root.findViewById(id)).getText().toString();
    }

    @Test
    public void beforeTheAppIsOpenedItInvitesTheUserToOpenIt() {
        Context ctx = ApplicationProvider.getApplicationContext();
        View root = render(ctx);
        assertEquals("Ayah for you", text(root, R.id.w_title));
        assertTrue(text(root, R.id.w_meaning).contains("Open Hifz Path"));
        assertEquals(View.GONE, root.findViewById(R.id.w_reason).getVisibility());
    }

    @Test
    public void showsTheAyahTheAppSent() {
        Context ctx = ApplicationProvider.getApplicationContext();
        String data = "{\"title\":\"Ayah for you\",\"reason\":\"Due for review today. Reviewing it now keeps it in your memory.\","
            + "\"arabic\":\"ٱلرَّحۡمَٰنِ ٱلرَّحِيمِ\",\"name\":\"Al-Fatihah · Ayah 3\",\"meaning\":\"The Entirely Merciful, the Especially Merciful\"}";
        ctx.getSharedPreferences(HifzWidgetPlugin.PREFS, Context.MODE_PRIVATE).edit().putString(HifzWidgetPlugin.KEY, data).commit();
        View root = render(ctx);
        assertEquals("Due for review today. Reviewing it now keeps it in your memory.", text(root, R.id.w_reason));
        assertEquals("ٱلرَّحۡمَٰنِ ٱلرَّحِيمِ", text(root, R.id.w_arabic));
        assertEquals("Al-Fatihah · Ayah 3", text(root, R.id.w_name));
        assertEquals("The Entirely Merciful, the Especially Merciful", text(root, R.id.w_meaning));
        assertEquals(View.VISIBLE, root.findViewById(R.id.w_reason).getVisibility());
    }

    @Test
    @Config(qualifiers = "ar")
    public void arabicPhoneGetsArabicTitleBeforeFirstOpen() {
        Context ctx = ApplicationProvider.getApplicationContext();
        assertEquals("آية لك", text(render(ctx), R.id.w_title));
    }
}
