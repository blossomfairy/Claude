package com.privatevault

import android.app.Activity
import android.app.AlertDialog
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.Color
import android.hardware.biometrics.BiometricManager.Authenticators.BIOMETRIC_STRONG
import android.hardware.biometrics.BiometricManager.Authenticators.DEVICE_CREDENTIAL
import android.hardware.biometrics.BiometricPrompt
import android.net.Uri
import android.os.Bundle
import android.os.CancellationSignal
import android.os.Handler
import android.os.Looper
import android.util.LruCache
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.BaseAdapter
import android.widget.Button
import android.widget.CheckBox
import android.widget.FrameLayout
import android.widget.GridView
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import java.util.concurrent.Executors

class MainActivity : Activity() {
    private val io = Executors.newSingleThreadExecutor()
    private val ui = Handler(Looper.getMainLooper())
    private val thumbs = LruCache<String, Bitmap>(200)
    private var items = emptyList<Item>()
    private var authInProgress = false

    private lateinit var lockView: LinearLayout
    private lateinit var vaultView: LinearLayout
    private lateinit var grid: GridView
    private lateinit var empty: TextView
    private lateinit var deleteOriginals: CheckBox

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val dp = resources.displayMetrics.density

        lockView = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER
            addView(TextView(context).apply { text = "🔒 Private Vault"; textSize = 26f; gravity = Gravity.CENTER })
            addView(Button(context).apply { text = "Unlock"; setOnClickListener { authenticate() } })
        }

        empty = TextView(this).apply {
            text = "Vault is empty.\nTap Import to add photos & videos."; gravity = Gravity.CENTER; textSize = 16f
        }
        grid = GridView(this).apply {
            numColumns = GridView.AUTO_FIT; columnWidth = (110 * dp).toInt()
            stretchMode = GridView.STRETCH_COLUMN_WIDTH
            horizontalSpacing = (3 * dp).toInt(); verticalSpacing = (3 * dp).toInt()
            adapter = Adapter()
            emptyView = empty
            setOnItemClickListener { _, _, pos, _ ->
                startActivity(Intent(this@MainActivity, ViewerActivity::class.java)
                    .putExtra("id", items[pos].id).putExtra("mime", items[pos].mime))
            }
            setOnItemLongClickListener { _, _, pos, _ -> confirmDelete(items[pos]); true }
        }
        deleteOriginals = CheckBox(this).apply { text = "Remove originals from gallery after import"; isChecked = true }

        val bar = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            addView(Button(context).apply { text = "Import"; setOnClickListener { pick() } })
            addView(Button(context).apply { text = "Lock"; setOnClickListener { Vault.lock(); render() } })
            addView(Button(context).apply {
                text = "Wipe"; setTextColor(Color.RED); setOnClickListener { confirmWipe() }
            })
        }
        vaultView = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            addView(bar); addView(deleteOriginals)
            addView(FrameLayout(context).apply {
                addView(grid); addView(empty)
            }, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f))
        }

        setContentView(FrameLayout(this).apply {
            fitsSystemWindows = true
            addView(lockView); addView(vaultView)
        })
    }

    override fun onResume() {
        super.onResume()
        Vault.pickerOpen = false
        render()
        if (!Vault.isUnlocked) authenticate()
    }

    private fun render() {
        val unlocked = Vault.isUnlocked
        lockView.visibility = if (unlocked) View.GONE else View.VISIBLE
        vaultView.visibility = if (unlocked) View.VISIBLE else View.GONE
        if (unlocked) reload() else { thumbs.evictAll(); items = emptyList() }
    }

    private fun reload() = io.execute {
        val list = runCatching { Vault.list() }.getOrDefault(emptyList())
        ui.post { items = list; (grid.adapter as BaseAdapter).notifyDataSetChanged() }
    }

    private fun authenticate() {
        if (authInProgress || Vault.isUnlocked) return
        val cipher = try {
            VaultCrypto.unlockCipher(Vault.wrappedKeyFile)
        } catch (e: Exception) {
            toast("Set a screen lock (PIN/pattern/password) on this device first.")
            return
        }
        authInProgress = true
        BiometricPrompt.Builder(this)
            .setTitle("Unlock Private Vault")
            .setAllowedAuthenticators(BIOMETRIC_STRONG or DEVICE_CREDENTIAL)
            .setConfirmationRequired(false)
            .build()
            .authenticate(BiometricPrompt.CryptoObject(cipher), CancellationSignal(), mainExecutor,
                object : BiometricPrompt.AuthenticationCallback() {
                    override fun onAuthenticationSucceeded(r: BiometricPrompt.AuthenticationResult) {
                        authInProgress = false
                        try {
                            Vault.unlock(VaultCrypto.finishUnlock(r.cryptoObject.cipher!!, Vault.wrappedKeyFile))
                        } catch (e: Exception) {
                            toast("Unlock failed.")
                        }
                        render()
                    }
                    override fun onAuthenticationError(code: Int, msg: CharSequence) {
                        authInProgress = false
                    }
                })
    }

    private fun pick() {
        Vault.pickerOpen = true
        startActivityForResult(Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE)
            type = "*/*"
            putExtra(Intent.EXTRA_MIME_TYPES, arrayOf("image/*", "video/*"))
            putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true)
        }, REQ_PICK)
    }

    @Deprecated("Framework API, no AndroidX by design")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        Vault.pickerOpen = false
        if (requestCode != REQ_PICK || resultCode != RESULT_OK || data == null || !Vault.isUnlocked) return
        val uris = mutableListOf<Uri>()
        data.clipData?.let { c -> for (i in 0 until c.itemCount) uris += c.getItemAt(i).uri }
        data.data?.let { if (it !in uris) uris += it }
        val del = deleteOriginals.isChecked
        toast("Encrypting ${uris.size} item(s)…")
        io.execute {
            var ok = 0; var removed = 0
            for (u in uris) runCatching { if (Vault.import(this, u, del)) removed++; ok++ }
            ui.post {
                val note = if (del && removed < ok) "\n${ok - removed} original(s) could not be auto-removed — delete them from your gallery manually." else ""
                toast("Secured $ok of ${uris.size}.$note")
                reload()
            }
        }
    }

    private fun confirmDelete(item: Item) = AlertDialog.Builder(this)
        .setMessage("Permanently delete this item from the vault?")
        .setPositiveButton("Delete") { _, _ -> io.execute { Vault.delete(item.id); ui.post { thumbs.remove(item.id); reload() } } }
        .setNegativeButton("Cancel", null).show()

    private fun confirmWipe() = AlertDialog.Builder(this)
        .setTitle("Wipe entire vault?")
        .setMessage("Destroys the encryption key and every file. Nothing can be recovered.")
        .setPositiveButton("Wipe everything") { _, _ -> io.execute { Vault.wipeAll(); ui.post { render() } } }
        .setNegativeButton("Cancel", null).show()

    private fun toast(s: String) = Toast.makeText(this, s, Toast.LENGTH_LONG).show()

    private inner class Adapter : BaseAdapter() {
        override fun getCount() = items.size
        override fun getItem(p: Int) = items[p]
        override fun getItemId(p: Int) = p.toLong()
        override fun getView(p: Int, convert: View?, parent: ViewGroup): View {
            val size = grid.columnWidth.takeIf { it > 0 } ?: (110 * resources.displayMetrics.density).toInt()
            val cell = (convert as? FrameLayout) ?: FrameLayout(this@MainActivity).apply {
                layoutParams = ViewGroup.LayoutParams(size, size)
                addView(ImageView(context).apply { scaleType = ImageView.ScaleType.CENTER_CROP; setBackgroundColor(Color.DKGRAY) })
                addView(TextView(context).apply { text = "▶"; textSize = 22f; setTextColor(Color.WHITE); gravity = Gravity.CENTER },
                    FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
            }
            val item = items[p]
            val iv = cell.getChildAt(0) as ImageView
            cell.getChildAt(1).visibility = if (item.isVideo) View.VISIBLE else View.GONE
            iv.tag = item.id
            val cached = thumbs.get(item.id)
            iv.setImageBitmap(cached)
            if (cached == null) io.execute {
                val b = if (Vault.isUnlocked) Vault.thumbnail(item.id) else null
                ui.post { if (b != null) { thumbs.put(item.id, b); if (iv.tag == item.id) iv.setImageBitmap(b) } }
            }
            return cell
        }
    }

    companion object { private const val REQ_PICK = 1 }
}
