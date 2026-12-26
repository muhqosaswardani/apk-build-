import pathlib
base = pathlib.Path('navil/android/app/src/main/java/com/bandnav/android')

def edit(name, pairs):
    p = base / name
    s = p.read_text()
    for a, b in pairs:
        assert a in s, (name, a)
        s = s.replace(a, b, 1)
    p.write_text(s)

edit('service/MiBandBleManager.kt', [('.take(40)', '.take(800)')])

edit('service/MiBandRpkInstaller.kt', [
    # Unggah lebih cepat supaya selesai sebelum sambungan direbut.
    ('Thread.sleep(90)', 'Thread.sleep(20)'),
    # Catat balasan band sesudah unggahan.
    ('            Thread.sleep(2_500)\n            // Drop the cached entry',
     '''            val until = System.currentTimeMillis() + 5_000
            while (System.currentTimeMillis() < until) {
                val r = transport.readNextDataFrame(until - System.currentTimeMillis(), onLog) ?: break
                val hex = MiWearProtocol.bytesToHex(decryptIfNeeded(keys, r))
                onLog("RPK balasan: ${hex.take(240)}")
            }
            // Drop the cached entry'''),
])

edit('service/MiBandSppClient.kt', [('maxAttempts: Int = 2,', 'maxAttempts: Int = 5,'), ('Thread.sleep(900)', 'Thread.sleep(2_500)')])

p = base / 'ui/BandHomeFragment.kt'
s = p.read_text()
i = s.index('override fun onViewCreated(')
j = s.index('{', s.index(')', i))
s = s[:j+1] + '\n        addLogButtons()' + s[j+1:]
k = s.rindex('\n}')
s = s[:k] + '''

    private fun fullLog(): String {
        val app = requireActivity().application as com.bandnav.android.BandNavApplication
        return app.bleManager.state.value.logs.reversed().joinToString("\\n")
            .replace(Regex("(?i)\\\\b[0-9a-f]{32}\\\\b"), "[kunci disembunyikan]")
    }

    private fun addLogButtons() {
        val text = _binding?.recentLogText ?: return
        val card = text.parent as android.view.ViewGroup
        val all = android.widget.Button(requireContext()).apply {
            this.text = "Lihat semua log"
            setOnClickListener {
                val view = android.widget.TextView(context).apply {
                    this.text = fullLog().ifEmpty { "Belum ada log." }
                    textSize = 11f
                    setTextIsSelectable(true)
                    setPadding(32, 16, 32, 16)
                }
                AlertDialog.Builder(requireContext())
                    .setTitle("Semua log")
                    .setView(android.widget.ScrollView(context).apply { addView(view) })
                    .setPositiveButton("Tutup", null)
                    .show()
            }
        }
        val copy = android.widget.Button(requireContext()).apply {
            this.text = "Salin log"
            setOnClickListener {
                val clip = context.getSystemService(android.content.Context.CLIPBOARD_SERVICE)
                    as android.content.ClipboardManager
                clip.setPrimaryClip(android.content.ClipData.newPlainText("Log NavTes", fullLog()))
                android.widget.Toast.makeText(context, "Log disalin", android.widget.Toast.LENGTH_SHORT).show()
            }
        }
        val at = card.indexOfChild(text)
        card.addView(all, at)
        card.addView(copy, at + 1)
    }''' + s[k:]
p.write_text(s)

# Selama memasang, hanya proses pemasang yang boleh menyambung atau memutus.
p = base / 'service/MiBandSppClient.kt'
s = p.read_text()
def sub(a, b, count=1):
    global s
    assert s.count(a) >= 1, a
    s = s.replace(a, b) if count == 0 else s.replace(a, b, count)

sub('forceFresh: Boolean = false,\n        onLog: (String) -> Unit\n    ): AuthReport = connectMutex.withLock {\n',
    'forceFresh: Boolean = false,\n        forInstall: Boolean = false,\n        onLog: (String) -> Unit\n    ): AuthReport = connectMutex.withLock {\n        if (isInstallingRpk && !forInstall) return@withLock AuthReport(false, "Sedang memasang aplikasi, tunggu.")\n')
sub('            close()\n            delay(350)', '            closeNow()\n            delay(350)')
sub('    ): AuthReport = connectMutex.withLock {\n        connectAndAuthInternal(macAddress, authKeyHex, onLog)',
    '    ): AuthReport = connectMutex.withLock {\n        if (isInstallingRpk) return@withLock AuthReport(false, "Sedang memasang aplikasi, tunggu.")\n        connectAndAuthInternal(macAddress, authKeyHex, onLog)')
sub('ensureConnected(prefs, forceFresh = true, onLog = onLog)', 'ensureConnected(prefs, forceFresh = true, forInstall = true, onLog = onLog)', 0)
sub('    ): AuthReport = withContext(Dispatchers.IO) {\n        isInstallingRpk = true\n',
    '    ): AuthReport = withContext(Dispatchers.IO) {\n        if (isInstallingRpk) return@withContext AuthReport(false, "Pemasangan sedang berjalan, tunggu.")\n        isInstallingRpk = true\n')
sub('    fun close() {\n', '    fun close() {\n        if (isInstallingRpk) return\n        closeNow()\n    }\n\n    private fun closeNow() {\n')
sub('        close()\n        Thread.sleep(250)', '        closeNow()\n        Thread.sleep(250)')
p.write_text(s)

# Pakai aplikasi band Navil asli (bisa menerima data navigasi), bukan rpk tes.
import subprocess
subprocess.run(['git', '-C', 'navil', 'checkout', '--', 'android/app/src/main/assets/navil.rpk'], check=True)

# Kalau unggahan sudah selesai lalu sambungan putus, cek daftar dulu; jangan hapus dan unggah ulang.
edit('service/MiBandRpkInstaller.kt', [
    ('var stage = "prewarm"\n', 'uploaded = false\n        var stage = "prewarm"\n'),
    ('val total = upload(blob, "RPK", onLog) { stage = it }\n', 'val total = upload(blob, "RPK", onLog) { stage = it }\n            uploaded = true\n'),
    ('    /** Sends a mass blob', '    @Volatile var uploaded = false\n\n    /** Sends a mass blob'),
])
edit('service/MiBandSppClient.kt', [
    ('                lastReport = installer.install(', '''                if (attempt > 1 && installer.uploaded && appFingerprints[packageId] != null) {
                    lastReport = AuthReport(true, "RPK OK, sudah ada di band.")
                    break
                }
                lastReport = installer.install('''),
])
