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
