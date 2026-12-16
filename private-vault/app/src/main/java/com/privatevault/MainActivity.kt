package com.privatevault

import android.app.Activity
import android.app.AlertDialog
import android.app.KeyguardManager
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Intent
import android.graphics.Bitmap
import android.graphics.Color
import android.graphics.drawable.BitmapDrawable
import android.hardware.biometrics.BiometricManager.Authenticators.BIOMETRIC_STRONG
import android.hardware.biometrics.BiometricManager.Authenticators.DEVICE_CREDENTIAL
import android.hardware.biometrics.BiometricPrompt
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.CancellationSignal
import android.os.Handler
import android.os.Looper
import android.security.keystore.UserNotAuthenticatedException
import android.text.InputType
import android.util.LruCache
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.view.WindowManager
import android.view.inputmethod.EditorInfo
import android.widget.BaseAdapter
import android.widget.Button
import android.widget.CheckBox
import android.widget.EditText
import android.widget.FrameLayout
import android.widget.GridView
import android.widget.HorizontalScrollView
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import com.google.zxing.BarcodeFormat
import com.google.zxing.qrcode.QRCodeWriter
import java.util.concurrent.Executors

class MainActivity : Activity() {
    // Listing, thumbnails and single deletes. Imports and wipe run on Importer's process-wide thread.
    private val io = Executors.newSingleThreadExecutor()
    private val ui = Handler(Looper.getMainLooper())
    private val thumbs = LruCache<String, Bitmap>(200)
    private var items = emptyList<Item>()
    private var authInProgress = false
    private var autoPrompt = true
    private var visible = false

    // Picked while the vault was locked behind the system picker; imported after the next unlock. Never written to disk.
    private var pendingUris: ArrayList<Uri>? = null
    private var pendingDelete = true
    private var pickDelete = true

    // Sharing steps that wait for a system file picker and the unlock after it. Never written to disk.
    // pendingOp: "send" (item + contact + target document), "receive" (package document), "addContact" (vault code text).
    private var pendingOp: String? = null
    private var pendingUri: Uri? = null
    private var pendingItem: String? = null
    private var pendingContact: ByteArray? = null
    private var pendingText: String? = null
    private val onLock = Runnable { if (!Vault.isUnlocked) render() }
    private val onChange = Runnable { if (Vault.isUnlocked && visible) reload() }

    // First-run choices, held until the Keystore prompt succeeds.
    private var setupDone = false
    private var newKek: ByteArray? = null
    private var newSalt: ByteArray? = null
    private var passDialog: AlertDialog? = null

    private lateinit var lockView: LinearLayout
    private lateinit var vaultView: LinearLayout
    private lateinit var grid: GridView
    private lateinit var empty: TextView
    private lateinit var status: TextView
    private lateinit var importBtn: Button
    private lateinit var deleteOriginals: CheckBox

    private val idle = Runnable { onIdle() }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val dp = resources.displayMetrics.density
        savedInstanceState?.let {
            @Suppress("DEPRECATION")
            pendingUris = it.getParcelableArrayList("pendingUris")
            pendingDelete = it.getBoolean("pendingDelete", true)
            pickDelete = it.getBoolean("pickDelete", true)
            pendingOp = it.getString("pendingOp")
            @Suppress("DEPRECATION")
            pendingUri = it.getParcelable("pendingUri")
            pendingItem = it.getString("pendingItem")
            pendingContact = it.getByteArray("pendingContact")
            pendingText = it.getString("pendingText")
        }
        // A lock that happens while another screen is on top must still drop this screen's decrypted thumbnails.
        Vault.addLockListener(onLock)
        // A capture is finished after the camera screen closed: show it once it is stored.
        Vault.addChangeListener(onChange)

        lockView = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER
            addView(TextView(context).apply { text = "🔒 Private Vault"; textSize = 26f; gravity = Gravity.CENTER })
            if (BuildConfig.DEBUG) addView(TextView(context).apply {
                text = "DEBUG BUILD: debuggable over USB. Do not store real photos in it."
                setTextColor(Color.RED); gravity = Gravity.CENTER
            })
            addView(Button(context).apply { text = "Unlock"; setOnClickListener { authenticate() } })
            addView(Button(context).apply {
                text = "Reset vault"; setTextColor(Color.RED)
                setOnClickListener { confirmWipe("Reset vault?") }
            })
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
                val item = items.getOrNull(pos) ?: return@setOnItemClickListener
                if (item.damaged) toast("This item is damaged and cannot be opened. Long-press to delete it.")
                else startActivity(Intent(this@MainActivity, ViewerActivity::class.java)
                    .putExtra("id", item.id).putExtra("mime", item.mime).putExtra("rot", item.rot))
            }
            setOnItemLongClickListener { _, _, pos, _ -> items.getOrNull(pos)?.let { itemMenu(it) }; true }
        }
        deleteOriginals = CheckBox(this).apply {
            text = "Remove originals from gallery after import"
            isChecked = savedInstanceState?.getBoolean("deleteOriginals", true) ?: true
        }
        status = TextView(this).apply { visibility = View.GONE; setPadding((8 * dp).toInt(), 0, 0, 0) }
        importBtn = Button(this).apply { text = "Import"; setOnClickListener { pick() } }

        val bar = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            addView(importBtn)
            addView(Button(context).apply {
                text = "Camera"
                setOnClickListener { startActivity(Intent(this@MainActivity, CameraActivity::class.java)) }
            })
            addView(Button(context).apply { text = "Share"; setOnClickListener { shareMenu() } })
            addView(Button(context).apply { text = "Lock"; setOnClickListener { Vault.lock(); render() } })
            addView(Button(context).apply {
                text = "Wipe"; setTextColor(Color.RED); setOnClickListener { confirmWipe("Wipe entire vault?") }
            })
        }
        vaultView = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            addView(HorizontalScrollView(context).apply { addView(bar) }); addView(deleteOriginals); addView(status)
            addView(FrameLayout(context).apply {
                addView(grid); addView(empty)
            }, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f))
        }

        setContentView(FrameLayout(this).apply {
            fitsSystemWindows = true
            addView(lockView); addView(vaultView)
        })
    }

    override fun onSaveInstanceState(out: Bundle) {
        super.onSaveInstanceState(out)
        pendingUris?.let { out.putParcelableArrayList("pendingUris", it) }
        out.putBoolean("pendingDelete", pendingDelete)
        out.putBoolean("pickDelete", pickDelete)
        out.putString("pendingOp", pendingOp)
        out.putParcelable("pendingUri", pendingUri)
        out.putString("pendingItem", pendingItem)
        out.putByteArray("pendingContact", pendingContact)
        out.putString("pendingText", pendingText)
        out.putBoolean("deleteOriginals", deleteOriginals.isChecked)
    }

    override fun onStart() {
        super.onStart()
        visible = true
        autoPrompt = true
        Importer.listener = { onImportUpdate() }
    }

    override fun onResume() {
        super.onResume()
        render()
        onImportUpdate()
        if (Vault.isUnlocked) startPending()
        else if (autoPrompt) { autoPrompt = false; authenticate() }
        armIdle()
    }

    override fun onStop() {
        super.onStop() // the app-wide callback locks the vault here when the app leaves the screen
        visible = false
        Importer.listener = null
        ui.removeCallbacks(idle)
        passDialog?.dismiss()
        // Do not keep decrypted thumbnails around while locked in the background.
        if (!Vault.isUnlocked) render()
    }

    override fun onDestroy() {
        super.onDestroy()
        Vault.removeLockListener(onLock)
        Vault.removeChangeListener(onChange)
        io.shutdown()
        newKek?.fill(0)
    }

    override fun onUserInteraction() = armIdle()

    private fun armIdle() {
        ui.removeCallbacks(idle)
        if (visible) ui.postDelayed(idle, VaultApp.IDLE_MS)
    }

    private fun onIdle() {
        if (!Vault.isUnlocked) return
        if (Importer.running) return armIdle() // locking would abort the import
        Vault.lock(); render()
    }

    private fun bg(task: () -> Unit) { runCatching { io.execute(task) } }

    private fun render() {
        val unlocked = Vault.isUnlocked
        lockView.visibility = if (unlocked) View.GONE else View.VISIBLE
        vaultView.visibility = if (unlocked) View.VISIBLE else View.GONE
        if (unlocked) reload() else {
            thumbs.evictAll(); items = emptyList()
            // A new adapter drops every cell and recycled view, so no decrypted bitmap stays referenced.
            grid.adapter = Adapter()
        }
    }

    private fun reload() = bg {
        val list = runCatching { Vault.list() }.getOrDefault(emptyList())
        ui.post { if (Vault.isUnlocked) { items = list; (grid.adapter as BaseAdapter).notifyDataSetChanged() } }
    }

    // ---------- Unlock ----------

    private fun deviceSecure() = getSystemService(KeyguardManager::class.java).isDeviceSecure

    private fun dropPending(why: String) {
        if (pendingUris != null) { pendingUris = null; toast("$why Your selection was not imported; the originals are untouched.") }
        val op = pendingOp ?: return
        // The empty document created for a package that will not be written is removed again.
        if (op == "send") pendingUri?.let { u -> bg { Importer.discardTarget(contentResolver, u) } }
        clearShare()
        toast("$why Nothing was shared or received.")
    }

    private fun clearShare() {
        pendingOp = null; pendingUri = null; pendingItem = null; pendingContact = null; pendingText = null
    }

    private fun authenticate() {
        if (authInProgress || Vault.isUnlocked) return
        if (VaultApp.tampered(this)) return toast("This build has been modified and will not open the vault.")
        val f = Vault.wrappedKeyFile
        if (!f.exists()) {
            // Never mint a new key over existing items: they would stay undecryptable and look like an empty vault.
            if (Vault.hasItems()) return unrecoverable()
            if (!deviceSecure()) return toast("Set a screen lock (PIN/pattern/password) on this device first.")
            if (!setupDone) return showSetup()
        }
        val cipher = try {
            VaultCrypto.unlockCipher(f)
        } catch (e: VaultUnrecoverableException) {
            return unrecoverable()
        } catch (e: UserNotAuthenticatedException) {
            return toast("Lock the phone, unlock it with your PIN/pattern/password, then try again.")
        } catch (e: Exception) {
            return toast(if (deviceSecure()) "Keystore error (${e.javaClass.simpleName}). Try again."
                else "Set a screen lock (PIN/pattern/password) on this device first.")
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
                        try {
                            val c = r.cryptoObject.cipher!!
                            if (!f.exists()) {
                                val kek = newKek
                                val dk = try { VaultCrypto.createVault(c, f, kek, newSalt ?: VaultCrypto.newSalt()) }
                                    catch (e: Exception) {
                                        // The passphrase key is gone with this attempt: the next one must ask again,
                                        // never silently create a vault without the passphrase the user chose.
                                        setupDone = false
                                        throw e
                                    }
                                    finally { kek?.fill(0); newKek = null; newSalt = null }
                                unlocked(dk)
                            } else {
                                val inner = VaultCrypto.openOuter(c, f)
                                if (VaultCrypto.hasPassphrase(f)) askPassphrase(inner, VaultCrypto.salt(f)) else unlocked(inner)
                            }
                        } catch (e: VaultUnrecoverableException) {
                            authInProgress = false
                            unrecoverable()
                        } catch (e: Exception) {
                            authInProgress = false
                            dropPending("Unlock failed.")
                            toast("Unlock failed (${e.javaClass.simpleName}).")
                        }
                    }
                    override fun onAuthenticationError(code: Int, msg: CharSequence) {
                        authInProgress = false
                        dropPending("Unlock was cancelled.")
                    }
                })
    }

    private fun unlocked(dk: ByteArray) {
        authInProgress = false
        if (!visible) { dk.fill(0); return }
        Vault.unlock(dk)
        render()
        startPending()
        armIdle()
    }

    private fun passwordField(hintText: String) = EditText(this).apply {
        hint = hintText
        inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
        imeOptions = EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING or EditorInfo.IME_FLAG_NO_EXTRACT_UI
    }

    private fun chars(e: EditText): CharArray = CharArray(e.length()).also { e.text.getChars(0, it.size, it, 0); e.text.clear() }

    /** First run: says what destroys the vault and offers a passphrase that the phone PIN cannot replace. */
    private fun showSetup() {
        val p1 = passwordField("Vault passphrase (optional, 8+ characters)")
        val p2 = passwordField("Repeat passphrase")
        val d = AlertDialog.Builder(this)
            .setTitle("Create vault")
            .setMessage("The vault opens with this phone's fingerprint/face or screen-lock PIN. " +
                "Anyone who knows the phone PIN could open it, unless you also set a vault passphrase below " +
                "(asked at every unlock; if you forget it, the vault is lost).\n\n" +
                "There is no backup and no recovery: uninstalling the app, clearing its data, a factory reset, " +
                "or REMOVING THE PHONE'S SCREEN LOCK destroys everything in the vault for good.")
            .setView(LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; addView(p1); addView(p2) })
            .setPositiveButton("Create", null)
            .setNegativeButton("Cancel", null)
            .create()
        show(d)
        d.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
            val a = chars(p1); val b = chars(p2)
            when {
                !a.contentEquals(b) -> { a.fill(' '); b.fill(' '); toast("The passphrases do not match.") }
                a.isNotEmpty() && a.size < 8 -> { a.fill(' '); b.fill(' '); toast("Use at least 8 characters, or leave both empty.") }
                a.isEmpty() -> { d.dismiss(); setupDone = true; authenticate() }
                else -> {
                    b.fill(' '); d.dismiss()
                    toast("Preparing passphrase…")
                    val salt = VaultCrypto.newSalt()
                    bg {
                        val kek = try { VaultCrypto.deriveKek(a, salt) } finally { a.fill(' ') }
                        ui.post {
                            if (!visible) kek.fill(0)
                            else { newKek = kek; newSalt = salt; setupDone = true; authenticate() }
                        }
                    }
                }
            }
        }
    }

    /** Second factor. [inner] is the passphrase-wrapped data key the Keystore just released; zeroed when done. */
    private fun askPassphrase(inner: ByteArray, salt: ByteArray) {
        if (!visible) { inner.fill(0); authInProgress = false; return }
        val p = passwordField("Vault passphrase")
        var submitted = false
        val d = AlertDialog.Builder(this)
            .setTitle("Vault passphrase")
            .setView(p)
            .setPositiveButton("Open") { _, _ ->
                submitted = true
                val pass = chars(p)
                bg {
                    val dk = try {
                        val kek = try { VaultCrypto.deriveKek(pass, salt) } finally { pass.fill(' ') }
                        try { VaultCrypto.openInner(inner, kek) } finally { kek.fill(0) }
                    } catch (_: Exception) { null }
                    ui.post {
                        if (dk != null) { inner.fill(0); unlocked(dk) }
                        else { toast("Wrong passphrase."); askPassphrase(inner, salt) }
                    }
                }
            }
            .setNegativeButton("Cancel", null)
            .create()
        d.setOnDismissListener {
            passDialog = null
            if (!submitted) { inner.fill(0); authInProgress = false; dropPending("Unlock was cancelled.") }
        }
        passDialog = d
        show(d)
    }

    /** The key is gone (screen lock removed, Keystore reset, key file lost). Says so and offers the only way out. */
    private fun unrecoverable() {
        pendingUris = null
        clearShare()
        show(AlertDialog.Builder(this)
            .setTitle("Vault cannot be opened")
            .setMessage("The vault's encryption key no longer exists or no longer matches. This happens when the " +
                "phone's screen lock was removed or reset, or the app's key data was lost. The items in the vault " +
                "cannot be recovered by anyone.\n\nReset the vault to start again with an empty one.")
            .setPositiveButton("Reset vault") { _, _ -> confirmWipe("Reset vault?") }
            .setNegativeButton("Cancel", null).create())
    }

    // ---------- Import ----------

    private fun pick() {
        pickDelete = deleteOriginals.isChecked
        // The picker covers the app, so the vault locks; the selection is imported after the next unlock.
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
        if (requestCode != REQ_PICK) return onShareResult(requestCode, if (resultCode == RESULT_OK) data else null)
        if (resultCode != RESULT_OK || data == null) return
        val uris = ArrayList<Uri>()
        data.clipData?.let { c -> for (i in 0 until c.itemCount) uris += c.getItemAt(i).uri }
        data.data?.let { if (it !in uris) uris += it }
        if (uris.isEmpty()) return
        // onResume follows: it prompts for unlock if needed and then starts the import.
        pendingUris = uris
        pendingDelete = pickDelete
    }

    private fun startPending() {
        startPendingShare()
        val uris = pendingUris ?: return
        pendingUris = null
        if (Importer.running) return toast("An import is already running. Try again when it is done.")
        val del = pendingDelete
        val foreign = uris.mapNotNull { it.authority }.filter { it !in SYSTEM_PROVIDERS }.distinct()
        if (foreign.isEmpty()) return Importer.start(applicationContext, uris, del)
        // Files from another app's provider are decoded inside this app; make that a conscious choice.
        show(AlertDialog.Builder(this)
            .setTitle("Import from another app?")
            .setMessage("These files are provided by: ${foreign.joinToString()}.\nOnly continue if you trust that app.")
            .setPositiveButton("Import") { _, _ ->
                if (Vault.isUnlocked) Importer.start(applicationContext, uris, del)
                else toast("The vault locked. Your selection was not imported.")
            }
            .setNegativeButton("Cancel", null).create())
    }

    private fun onImportUpdate() {
        val running = Importer.running
        status.text = Importer.progress
        status.visibility = if (running) View.VISIBLE else View.GONE
        importBtn.isEnabled = !running
        // Screen-off locks the vault, which would abort the import.
        if (running) window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        else window.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        Importer.report?.let { text ->
            Importer.report = null
            show(AlertDialog.Builder(this).setTitle("Private Vault").setMessage(text).setPositiveButton("OK", null).create())
            if (Vault.isUnlocked) reload()
        }
    }

    // ---------- Vault-to-vault sharing: only vault codes (public keys) and .pvshare ciphertext leave the app ----------

    /** Runs [task] on the worker thread with a private key copy; says so when the vault is locked or it fails. */
    private fun <T> withKey(task: (ByteArray) -> T, then: (T) -> Unit) = bg {
        val k = try { Vault.keyCopy() } catch (_: IllegalStateException) { return@bg }
        val r = try { Result.success(task(k)) } catch (t: Throwable) { Result.failure(t) } finally { k.fill(0) }
        ui.post {
            if (isDestroyed) return@post
            r.fold(then) { toast((it as? ShareException)?.message ?: "Sharing data could not be read or written (${it.javaClass.simpleName}).") }
        }
    }

    private fun shareMenu() = show(AlertDialog.Builder(this)
        .setTitle("Share between vaults")
        .setItems(arrayOf(
            "My vault code (QR)", "Add contact: scan their code", "Add contact: paste their code",
            "Add contact: open a .pvid file", "Contacts", "Receive a .pvshare package"
        )) { _, which ->
            when (which) {
                0 -> withMyCode { showMyCode(it) }
                1 -> startActivityForResult(Intent(this, CameraActivity::class.java).putExtra(CameraActivity.EXTRA_SCAN, true), REQ_SCAN)
                2 -> pasteCode()
                3 -> openDocument(REQ_OPEN_ID)
                4 -> showContacts()
                5 -> openDocument(REQ_RECEIVE)
            }
        }.setNegativeButton("Close", null).create())

    // The pickers cover the app, so the vault locks; the step continues after the next unlock.
    private fun openDocument(req: Int) = startActivityForResult(
        Intent(Intent.ACTION_OPEN_DOCUMENT).apply { addCategory(Intent.CATEGORY_OPENABLE); type = "*/*" }, req)

    private fun createDocument(req: Int, name: String) = startActivityForResult(
        Intent(Intent.ACTION_CREATE_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE); type = "application/octet-stream"; putExtra(Intent.EXTRA_TITLE, name)
        }, req)

    /** This vault's identity, created (two P-256 key pairs, stored encrypted in the vault) on first use. */
    private fun withMyCode(then: (MyCode) -> Unit) = withKey({ Vault.myCode(it) }) { mine ->
        if (mine != null) return@withKey then(mine)
        val name = EditText(this).apply { setText(PvShare.clipName(Build.MODEL ?: "My vault")); setSingleLine() }
        show(AlertDialog.Builder(this)
            .setTitle("Name this vault")
            .setMessage("Sharing needs an identity for this vault. It is created now and kept inside the vault. " +
                "The name is shown to people you give your vault code to.")
            .setView(name)
            .setPositiveButton("Create") { _, _ ->
                val n = PvShare.clipName(name.text.toString()).ifEmpty { "Vault" }
                withKey({ Vault.myCode(it, n)!! }, then)
            }
            .setNegativeButton("Cancel", null).create())
    }

    private fun showMyCode(mine: MyCode) {
        val m = try { QRCodeWriter().encode(mine.text, BarcodeFormat.QR_CODE, 0, 0) } catch (e: Exception) { return toast("The code could not be drawn.") }
        val px = IntArray(m.width * m.height) { if (m.get(it % m.width, it / m.width)) Color.BLACK else Color.WHITE }
        val bmp = Bitmap.createBitmap(px, m.width, m.height, Bitmap.Config.RGB_565)
        val dm = resources.displayMetrics
        val side = (minOf(dm.widthPixels, dm.heightPixels) * 0.7f).toInt()
        val view = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER_HORIZONTAL
            addView(ImageView(context).apply {
                // Sharp module edges: no smoothing when the small matrix is scaled up.
                setImageDrawable(BitmapDrawable(resources, bmp).apply { isFilterBitmap = false; setAntiAlias(false) })
                scaleType = ImageView.ScaleType.FIT_CENTER
            }, LinearLayout.LayoutParams(side, side))
            addView(TextView(context).apply {
                text = "Let the other person scan this with \"Add contact\" in their Private Vault, or send them the code as text " +
                    "or a .pvid file. It contains only public keys. Then both of you compare the safety code."
            })
        }
        show(AlertDialog.Builder(this)
            .setTitle("My vault code: ${mine.name}")
            .setView(view)
            .setPositiveButton("Copy as text") { _, _ ->
                getSystemService(ClipboardManager::class.java).setPrimaryClip(ClipData.newPlainText("Private Vault code", mine.text))
                toast("Vault code copied (public keys only).")
            }
            .setNeutralButton("Save .pvid file") { _, _ -> pendingText = mine.text; createDocument(REQ_SAVE_ID, "my-vault.pvid") }
            .setNegativeButton("Close", null).create())
    }

    private fun pasteCode() {
        val e = EditText(this).apply { hint = "PVID1:…"; inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS }
        show(AlertDialog.Builder(this).setTitle("Paste the other vault's code").setView(e)
            .setPositiveButton("Next") { _, _ -> confirmContact(e.text.toString()) }
            .setNegativeButton("Cancel", null).create())
    }

    /** Results of the scanner and of the system file pickers used for sharing. */
    private fun onShareResult(req: Int, data: Intent?) {
        val uri = data?.data
        when (req) {
            REQ_SCAN -> data?.getStringExtra(CameraActivity.EXTRA_CODE)?.let { pendingText = it; pendingOp = "addContact" }
            REQ_SEND -> if (uri != null && pendingItem != null && pendingContact != null) { pendingUri = uri; pendingOp = "send" } else clearShare()
            REQ_RECEIVE -> if (uri != null) { pendingUri = uri; pendingOp = "receive" }
            REQ_SAVE_ID -> {
                // The vault code is public, so it is written right away, without the vault.
                val text = pendingText
                pendingText = null
                if (uri != null && text != null) bg {
                    val ok = runCatching { Importer.openTruncated(contentResolver, uri).use { it.write(text.toByteArray()) } }.isSuccess
                    ui.post { toast(if (ok) "Vault code saved." else "The file could not be written.") }
                }
            }
            REQ_OPEN_ID -> if (uri != null) bg {
                // Read without the vault; only checked and shown after the next unlock.
                val text = runCatching {
                    contentResolver.openInputStream(uri)!!.use { i -> val b = ByteArray(1024); val n = i.read(b); String(b, 0, maxOf(n, 0)) }
                }.getOrNull()
                ui.post {
                    if (text == null) return@post toast("The file could not be read.")
                    pendingText = text; pendingOp = "addContact"
                    if (Vault.isUnlocked && visible) startPending()
                }
            }
        }
        // onResume follows: it prompts for unlock if needed and then continues the pending step.
    }

    private fun startPendingShare() {
        val op = pendingOp ?: return
        val uri = pendingUri; val item = pendingItem; val contact = pendingContact; val text = pendingText
        clearShare()
        when (op) {
            "addContact" -> if (text != null) confirmContact(text)
            "send", "receive" -> {
                if (uri == null) return
                if (Importer.running) {
                    if (op == "send") bg { Importer.discardTarget(contentResolver, uri) }
                    return toast("Another import or transfer is still running. Try again when it is done.")
                }
                if (op == "receive") Importer.receive(applicationContext, uri)
                else if (item != null && contact != null) Importer.send(applicationContext, item, contact, uri)
            }
        }
    }

    private fun grouped(code: String) = code.split(' ').chunked(3).joinToString("\n") { it.joinToString("  ") }

    /**
     * The only way a contact is ever stored: the code is decoded and validated, the safety code is shown,
     * and the user states that it matches what the other vault shows.
     */
    private fun confirmContact(raw: String) {
        val idn = try { PvShare.decodeIdentity(raw.trim()) } catch (e: ShareException) { return toast("${e.message}.") }
        withMyCode { mine ->
            val id = idn.id
            if (id.contentEquals(mine.id)) return@withMyCode toast("That is this vault's own code.")
            val name = EditText(this).apply { setText(idn.name); setSingleLine() }
            val view = LinearLayout(this).apply {
                orientation = LinearLayout.VERTICAL
                addView(TextView(context).apply { text = "Name for this contact (the name in the code is not verified):" })
                addView(name)
                addView(TextView(context).apply {
                    text = grouped(PvShare.safetyCode(mine.id, id)); textSize = 24f; gravity = Gravity.CENTER
                    typeface = android.graphics.Typeface.MONOSPACE
                })
                addView(TextView(context).apply {
                    text = "Compare this safety code with the one the OTHER vault shows for you: side by side in person, or read " +
                        "aloud on a call where you recognise the voice. Not over the chat or mail that delivered the code.\n\n" +
                        "If a single digit differs, someone swapped the code on the way: cancel. Items you send to a contact " +
                        "can be opened by whoever holds that vault and can never be taken back."
                })
            }
            show(AlertDialog.Builder(this)
                .setTitle("Do the safety codes match?")
                .setView(view)
                .setPositiveButton("They match: add contact") { _, _ ->
                    val n = PvShare.clipName(name.text.toString()).ifEmpty { "Contact" }
                    withKey({ Vault.addContact(it, Contact(id, n)) }) { toast("Contact \"$n\" added.") }
                }
                .setNegativeButton("Cancel", null).create())
        }
    }

    private fun showContacts() = withKey({ Vault.contacts(it) }) { list ->
        if (list.isEmpty()) return@withKey toast("No contacts yet. Use \"Add contact\" and compare the safety code.")
        show(AlertDialog.Builder(this).setTitle("Contacts")
            .setItems(list.map { it.name }.toTypedArray()) { _, i ->
                val c = list[i]
                withMyCode { mine ->
                    show(AlertDialog.Builder(this).setTitle(c.name)
                        .setMessage("Safety code with this contact:\n\n${grouped(PvShare.safetyCode(mine.id, c.id))}\n\n" +
                            "Deleting the contact stops this vault from accepting packages from it and from sending to it. " +
                            "It does not take back anything already shared.")
                        .setPositiveButton("Delete contact") { _, _ ->
                            withKey({ Vault.removeContact(it, c.id) }) { toast("Contact deleted.") }
                        }
                        .setNegativeButton("Close", null).create())
                }
            }.setNegativeButton("Close", null).create())
    }

    private fun itemMenu(item: Item) {
        if (item.damaged) return confirmDelete(item)
        show(AlertDialog.Builder(this)
            .setTitle(if (item.from.isEmpty()) "Item" else "Received from ${item.from}")
            .setItems(arrayOf("Send to a contact (encrypted)", "Delete")) { _, which ->
                if (which == 0) sendItem(item) else confirmDelete(item)
            }.setNegativeButton("Cancel", null).create())
    }

    private fun sendItem(item: Item) = withKey({ Vault.contacts(it) }) { list ->
        if (list.isEmpty()) return@withKey toast("Add the other vault as a contact first (Share > Add contact).")
        show(AlertDialog.Builder(this).setTitle("Send to")
            .setItems(list.map { it.name }.toTypedArray()) { _, i ->
                val c = list[i]
                show(AlertDialog.Builder(this).setTitle("Send to ${c.name}?")
                    .setMessage("The item is encrypted so that only ${c.name}'s vault can open it, and saved as a .pvshare file " +
                        "where you choose next. You then send that file yourself (the vault has no network access).\n\n" +
                        "This cannot be undone: once ${c.name} has received it, you cannot delete it from their vault, and " +
                        "nothing stops them from photographing their screen.")
                    .setPositiveButton("Choose where to save") { _, _ ->
                        pendingItem = item.id; pendingContact = c.id
                        // A random name: the package must not reveal the item's name or date to whoever carries it.
                        val tag = ByteArray(4).also { java.security.SecureRandom().nextBytes(it) }.joinToString("") { "%02x".format(it) }
                        createDocument(REQ_SEND, "vault-$tag.pvshare")
                    }
                    .setNegativeButton("Cancel", null).create())
            }.setNegativeButton("Cancel", null).create())
    }

    // ---------- Delete / wipe ----------

    private fun confirmDelete(item: Item) = show(AlertDialog.Builder(this)
        .setMessage("Delete this item from the vault? It cannot be restored. (Only Wipe destroys the key; " +
            "a deleted item's encrypted remains may stay on the phone's storage until overwritten.)")
        .setPositiveButton("Delete") { _, _ -> bg { Vault.delete(item.id); ui.post { thumbs.remove(item.id); reload() } } }
        .setNegativeButton("Cancel", null).create())

    private fun confirmWipe(title: String) = show(AlertDialog.Builder(this)
        .setTitle(title)
        .setMessage("Destroys the encryption key and every file in the vault. Nothing can be recovered.")
        .setPositiveButton("Wipe everything") { _, _ ->
            reauth {
                Vault.lock() // also stops a running import
                render()
                clearShare()
                Importer.run {
                    val keyGone = Vault.wipeAll()
                    ui.post {
                        setupDone = false; render()
                        if (keyGone) toast("Vault wiped.")
                        else show(AlertDialog.Builder(this).setTitle("Wipe incomplete")
                            .setMessage("All vault files were removed, but the phone did not confirm that the hardware key was " +
                                "destroyed. To be sure nothing can be recovered, open Android Settings > Apps > Private Vault > " +
                                "Storage and clear the app's storage, or uninstall the app.")
                            .setPositiveButton("OK", null).create())
                    }
                }
            }
        }
        .setNegativeButton("Cancel", null).create())

    /** Fresh fingerprint/face/PIN check before a destructive action. Skipped only when the device has no screen lock at all. */
    private fun reauth(action: () -> Unit) {
        if (!deviceSecure()) return action()
        if (authInProgress) return
        authInProgress = true
        BiometricPrompt.Builder(this)
            .setTitle("Confirm wipe")
            .setAllowedAuthenticators(BIOMETRIC_STRONG or DEVICE_CREDENTIAL)
            .build()
            .authenticate(CancellationSignal(), mainExecutor, object : BiometricPrompt.AuthenticationCallback() {
                override fun onAuthenticationSucceeded(r: BiometricPrompt.AuthenticationResult) {
                    authInProgress = false
                    action()
                }
                override fun onAuthenticationError(code: Int, msg: CharSequence) { authInProgress = false }
            })
    }

    /** Dialog windows get the same protection as the activity window. */
    private fun show(d: AlertDialog) {
        if (isFinishing || isDestroyed) return
        d.window?.let { VaultApp.harden(it) }
        d.show()
    }

    private fun toast(s: String) = Toast.makeText(this, s, Toast.LENGTH_LONG).show()

    private inner class Adapter : BaseAdapter() {
        override fun getCount() = items.size
        override fun getItem(p: Int) = items.getOrNull(p)
        override fun getItemId(p: Int) = p.toLong()
        override fun getView(p: Int, convert: View?, parent: ViewGroup): View {
            val size = grid.columnWidth.takeIf { it > 0 } ?: (110 * resources.displayMetrics.density).toInt()
            val cell = (convert as? FrameLayout) ?: FrameLayout(this@MainActivity).apply {
                layoutParams = ViewGroup.LayoutParams(size, size)
                addView(ImageView(context).apply { scaleType = ImageView.ScaleType.CENTER_CROP; setBackgroundColor(Color.DKGRAY) })
                addView(TextView(context).apply { textSize = 22f; setTextColor(Color.WHITE); gravity = Gravity.CENTER },
                    FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
            }
            val iv = cell.getChildAt(0) as ImageView
            val mark = cell.getChildAt(1) as TextView
            val item = items.getOrNull(p)
            iv.tag = item?.id
            iv.rotation = (item?.rot ?: 0).toFloat() // square cell: turning it keeps its bounds
            if (item == null || item.damaged) {
                iv.setImageBitmap(null)
                mark.text = if (item == null) "" else "⚠"
                mark.visibility = View.VISIBLE
                return cell
            }
            mark.text = "▶"
            mark.visibility = if (item.isVideo) View.VISIBLE else View.GONE
            val cached = thumbs.get(item.id)
            iv.setImageBitmap(cached)
            if (cached == null) bg {
                val b = if (Vault.isUnlocked) Vault.thumbnail(item.id) else null
                ui.post {
                    if (b != null && Vault.isUnlocked) { thumbs.put(item.id, b); if (iv.tag == item.id) iv.setImageBitmap(b) }
                }
            }
            return cell
        }
    }

    companion object {
        private const val REQ_PICK = 1
        private const val REQ_SCAN = 2
        private const val REQ_SEND = 3
        private const val REQ_RECEIVE = 4
        private const val REQ_SAVE_ID = 5
        private const val REQ_OPEN_ID = 6
        private val SYSTEM_PROVIDERS = setOf(
            "com.android.providers.media.documents",
            "com.android.externalstorage.documents",
            "com.android.providers.downloads.documents",
        )
    }
}
