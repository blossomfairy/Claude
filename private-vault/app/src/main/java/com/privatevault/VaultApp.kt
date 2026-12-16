package com.privatevault

import android.app.Activity
import android.app.Application
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.ApplicationInfo
import android.os.Build
import android.os.Bundle
import android.view.View
import android.view.Window
import android.view.WindowManager

class VaultApp : Application() {
    private var started = 0

    override fun onCreate() {
        super.onCreate()
        Vault.init(this)
        registerActivityLifecycleCallbacks(object : ActivityLifecycleCallbacks {
            override fun onActivityCreated(a: Activity, s: Bundle?) {
                harden(a.window)
                if (Build.VERSION.SDK_INT >= 33) a.setRecentsScreenshotEnabled(false)
            }
            override fun onActivityStarted(a: Activity) { started++ }
            override fun onActivityStopped(a: Activity) {
                started--
                // App left the screen (home, app switch, system picker, screen off): drop the key from memory.
                // A relaunch for a configuration change is not leaving: the new instance starts right after.
                if (started <= 0 && !a.isChangingConfigurations) Vault.lock()
            }
            override fun onActivityResumed(a: Activity) {}
            override fun onActivityPaused(a: Activity) {}
            override fun onActivitySaveInstanceState(a: Activity, o: Bundle) {}
            override fun onActivityDestroyed(a: Activity) {}
        })
        // Screen off always locks, whatever the activity state. Protected system broadcast.
        val off = object : BroadcastReceiver() {
            override fun onReceive(c: Context, i: Intent) = Vault.lock()
        }
        val filter = IntentFilter(Intent.ACTION_SCREEN_OFF)
        if (Build.VERSION.SDK_INT >= 33) registerReceiver(off, filter, Context.RECEIVER_NOT_EXPORTED)
        else registerReceiver(off, filter)
    }

    override fun onTrimMemory(level: Int) {
        super.onTrimMemory(level)
        if (level >= TRIM_MEMORY_UI_HIDDEN) Vault.lock()
    }

    companion object {
        /** How long an unlocked vault may sit untouched on screen. */
        const val IDLE_MS = 2 * 60_000L

        /**
         * Applied to every activity and dialog window: blocks screenshots, screen recording, casting and
         * the recent-apps preview, hides other apps' overlays (API 31+) and drops touches that arrive
         * while another window covers this one.
         */
        fun harden(w: Window) {
            w.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
            if (Build.VERSION.SDK_INT >= 31) w.setHideOverlayWindows(true)
            w.decorView.filterTouchesWhenObscured = true
            w.decorView.importantForAutofill = View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS
        }

        /** A release build that is somehow debuggable has been tampered with; it must not open the vault. */
        fun tampered(c: Context) =
            !BuildConfig.DEBUG && (c.applicationInfo.flags and ApplicationInfo.FLAG_DEBUGGABLE) != 0
    }
}
