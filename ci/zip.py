import pathlib
p=pathlib.Path('navil/android/app/src/main/java/com/bandnav/android/ui/BandSetupFragment.kt')
s=p.read_text()
def rep(a,b):
    global s
    assert a in s,a
    s=s.replace(a,b,1)
rep('    override fun onCreateView(','''    private val pickLog = registerForActivityResult(
        androidx.activity.result.contract.ActivityResultContracts.OpenDocument()
    ) { uri -> if (uri != null) readLog(uri) }

    private fun readLog(uri: android.net.Uri) {
        val resolver = requireContext().contentResolver
        binding.keyStatusText.text = "Membaca file..."
        viewLifecycleOwner.lifecycleScope.launch {
            val key = kotlinx.coroutines.withContext(kotlinx.coroutines.Dispatchers.IO) {
                runCatching {
                    resolver.openInputStream(uri)?.use { findKey(it, 0) }
                }.getOrNull()
            }
            if (key == null) {
                binding.keyStatusText.text = "Kunci tidak ditemukan di file ini. Coba ZIP log yang lain."
            } else {
                binding.keyInput.setText(key)
                binding.parseKeyButton.performClick()
            }
        }
    }

    private fun findKey(input: java.io.InputStream, depth: Int): String? {
        val regex = Regex("(?:encrypt_?key|auth_?key)[^A-Fa-f0-9]{0,12}([A-Fa-f0-9]{32})(?![A-Fa-f0-9])", RegexOption.IGNORE_CASE)
        val zip = java.util.zip.ZipInputStream(input)
        var found: String? = null
        while (true) {
            val entry = zip.nextEntry ?: break
            if (entry.isDirectory) continue
            var data = zip.readBytes()
            if (data.size > 2 && data[0] == 0x50.toByte() && data[1] == 0x4B.toByte() && depth < 2) {
                findKey(data.inputStream(), depth + 1)?.let { found = it }
                continue
            }
            if (data.size > 2 && data[0] == 0x1F.toByte() && data[1] == 0x8B.toByte()) {
                data = java.util.zip.GZIPInputStream(data.inputStream()).readBytes()
            }
            regex.findAll(String(data, Charsets.UTF_8)).lastOrNull()?.let { found = it.groupValues[1] }
        }
        return found
    }

    override fun onCreateView(''')
rep('        binding.parseKeyButton.setOnClickListener {','''        val pick = Button(requireContext()).apply {
            text = "Pilih file log (ZIP)"
            setOnClickListener { pickLog.launch(arrayOf("*/*")) }
        }
        val parent = binding.parseKeyButton.parent as ViewGroup
        val card = parent.parent as ViewGroup
        card.addView(pick, card.indexOfChild(parent))

        binding.parseKeyButton.setOnClickListener {''')
p.write_text(s)
for k in pathlib.Path('navil/android/app/src/main/java').rglob('*.kt'):
    k.write_text(k.read_text().replace('Scan Mi Band 9','Cari Mi Band').replace('select your Mi Band 9','select your Mi Band 10'))
s=p.read_text()
a='val mac = parsed?.macAddress ?: '
assert a in s
s=s.replace(a,'''val bonded = try {
                android.bluetooth.BluetoothAdapter.getDefaultAdapter()?.bondedDevices
                    ?.firstOrNull { it.name?.contains("Smart Band", true) == true }?.address
            } catch (e: SecurityException) { null }
            val mac = parsed?.macAddress ?: bonded ?: ''',1)
rep2='        binding.parseKeyButton.setOnClickListener {'
s=s.replace(rep2,'''        (parent as? android.widget.LinearLayout)?.let { row ->
            row.orientation = android.widget.LinearLayout.VERTICAL
            for (i in 0 until row.childCount) row.getChildAt(i).layoutParams =
                android.widget.LinearLayout.LayoutParams(-1, -2)
        }

'''+rep2,1)
p.write_text(s)

# Transport SPP: coba semua jalur
import shutil
base = pathlib.Path('navil/android/app/src/main/java/com/bandnav/android')
shutil.copy('ci/MiBandSppTransport.kt', base / 'service/MiBandSppTransport.kt')
app = base / 'BandNavApplication.kt'
a = app.read_text()
assert 'override fun onCreate() {' in a and 'class BandNavApplication' in a
a = a.replace('override fun onCreate() {', 'override fun onCreate() {\n        context = applicationContext', 1)
i = a.index('{', a.index('class BandNavApplication'))
a = a[:i+1] + '\n    companion object { lateinit var context: android.content.Context }\n' + a[i+1:]
app.write_text(a)
client = base / 'service/MiBandSppClient.kt'
c = client.read_text().replace('(ch 5)', '')
client.write_text(c)

exec(open('ci/log.py').read())
exec(open('ci/halus.py').read())
