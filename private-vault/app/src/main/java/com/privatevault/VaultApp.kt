package com.privatevault

import android.app.Activity
import android.app.Application
import android.os.Build
import android.os.Bundle
import android.view.WindowManager

class VaultApp : Application() {
    private var started = 0

    override fun onCreate() {
        super.onCreate()
        Vault.init(this)
        registerActivityLifecycleCallbacks(object : ActivityLifecycleCallbacks {
            override fun onActivityCreated(a: Activity, s: Bundle?) = harden(a)
            override fun onActivityStarted(a: Activity) { started++ }
            override fun onActivityStopped(a: Activity) {
                started--
                // App left the screen (home, app switch, screen off): drop the key from memory.
                if (started <= 0 && !Vault.pickerOpen) Vault.lock()
            }
            override fun onActivityResumed(a: Activity) {}
            override fun onActivityPaused(a: Activity) {}
            override fun onActivitySaveInstanceState(a: Activity, o: Bundle) {}
            override fun onActivityDestroyed(a: Activity) {}
        })
    }

    override fun onTrimMemory(level: Int) {
        super.onTrimMemory(level)
        if (level >= TRIM_MEMORY_UI_HIDDEN && !Vault.pickerOpen) Vault.lock()
    }

    companion object {
        /** Blocks screenshots, screen recording, casting, and the recent-apps preview. */
        fun harden(a: Activity) {
            a.window.setFlags(WindowManager.LayoutParams.FLAG_SECURE, WindowManager.LayoutParams.FLAG_SECURE)
            if (Build.VERSION.SDK_INT >= 33) a.setRecentsScreenshotEnabled(false)
            if (Build.VERSION.SDK_INT >= 31) a.window.decorView.importantForAutofill =
                android.view.View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS
        }
    }
}
