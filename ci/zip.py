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
            if (entry.name.endsWith(".zip", true) && depth < 2) {
                findKey(zip, depth + 1)?.let { found = it }
            } else {
                val stream: java.io.InputStream =
                    if (entry.name.endsWith(".gz", true)) java.util.zip.GZIPInputStream(zip) else zip
                stream.bufferedReader().forEachLine { line ->
                    regex.find(line)?.let { found = it.groupValues[1] }
                }
            }
        }
        return found
    }

    override fun onCreateView(''')
rep('        binding.parseKeyButton.setOnClickListener {','''        val pick = Button(requireContext()).apply {
            text = "Pilih file log (ZIP)"
            setOnClickListener { pickLog.launch(arrayOf("*/*")) }
        }
        val parent = binding.parseKeyButton.parent as ViewGroup
        parent.addView(pick, parent.indexOfChild(binding.parseKeyButton))

        binding.parseKeyButton.setOnClickListener {''')
p.write_text(s)
