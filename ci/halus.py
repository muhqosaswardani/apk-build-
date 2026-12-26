import pathlib, re
base = pathlib.Path('navil/android/app/src/main/java/com/bandnav/android')
def edit(name, pairs):
    p = base / name
    s = p.read_text()
    for a, b in pairs:
        assert a in s, (name, a)
        s = s.replace(a, b)
    p.write_text(s)

# Simulasi: gerak tiap 100 ms, rute demo juga digeser sedikit-sedikit.
edit('service/NavigationRepository.kt', [
    ('SIMULATION_TICK_MS = 1_200L', 'SIMULATION_TICK_MS = 100L'),
    ('if (isDemo) {', 'if (false) {'),
    ('                _isSimulating.value = false\n            }\n        }\n    }',
     '''                if (isDemo && isActive) startSimulation(scope) else _isSimulating.value = false
            }
        }
    }'''),
])
# Rute demo sebelumnya masih tersimpan saat diulang, jadi tandai lewat nama kelas.
p = base / 'service/NavigationRepository.kt'
s = p.read_text()
s = s.replace('val isDemo = existingRoute == null', 'val isDemo = existingRoute == null || existingRoute === demoRoute')
s = s.replace('buildDemoRoute(_state.value.location ?: GeoCoord(-6.9175, 107.6191))',
              'buildDemoRoute(_state.value.location ?: GeoCoord(-6.9175, 107.6191)).also { demoRoute = it }')
s = s.replace('    fun startSimulation(', '    private var demoRoute: RouteData? = null\n\n    fun startSimulation(', 1)
p.write_text(s)

# Peta HP: penanda dan kamera meluncur, garis rute tidak dibuat ulang tiap gerak.
f = base / 'ui/NavigationFragment.kt'
s = f.read_text()
a = s.index('        state.location?.let { loc ->\n            if (!centeredOnce')
b = s.index('        val routeDest = ', a)
s = s[:a] + s[b:]
s = s.replace('        updateRouteOverlay(state)\n    }', '        glide(state)\n    }', 1)
s = s.replace('    private fun updateRouteOverlay(state: NavUiState) {', '''    private var glider: android.animation.ValueAnimator? = null
    private var shown: GeoCoord? = null
    private var shownHeading = 0f
    private var lastMoveMs = 0L
    private var drawnRoute: Any? = null

    private fun glide(state: NavUiState) {
        glider?.cancel()
        val to = state.location ?: return updateRouteOverlay(state)
        val from = shown ?: to
        val fromHeading = shownHeading
        val turn = ((state.headingDegrees - fromHeading + 540f) % 360f) - 180f
        val now = android.os.SystemClock.elapsedRealtime()
        val ms = (now - lastMoveMs).coerceIn(80L, 1000L)
        lastMoveMs = now
        glider = android.animation.ValueAnimator.ofFloat(0f, 1f).apply {
            duration = ms
            interpolator = android.view.animation.LinearInterpolator()
            addUpdateListener {
                val t = it.animatedValue as Float
                val here = GeoCoord(
                    from.latitude + (to.latitude - from.latitude) * t,
                    from.longitude + (to.longitude - from.longitude) * t
                )
                shown = here
                shownHeading = fromHeading + turn * t
                val b = _binding ?: return@addUpdateListener
                if (!centeredOnce || state.isNavigating) {
                    b.mapView.controller.setCenter(GeoPoint(here.latitude, here.longitude))
                    centeredOnce = true
                }
                updateRouteOverlay(state.copy(location = here, headingDegrees = shownHeading))
            }
            start()
        }
    }

    private fun updateRouteOverlay(state: NavUiState) {''', 1)
s = s.replace('listOfNotNull(routeOverlay, markersOverlay).forEach { overlays.remove(it) }', '''markersOverlay?.let { overlays.remove(it) }
        val newRoute = drawnRoute !== state.activeRoute || (routeOverlay != null && routeOverlay !in overlays)
        if (newRoute) routeOverlay?.let { overlays.remove(it) }''', 1)
s = s.replace('routeOverlay = geometry.takeIf { it.size > 1 }?.let { points ->', 'if (newRoute) routeOverlay = geometry.takeIf { it.size > 1 }?.let { points ->', 1)
s = s.replace('markersOverlay = RouteMarkersOverlay(', 'drawnRoute = state.activeRoute\n        markersOverlay = RouteMarkersOverlay(', 1)
s = s.replace('"Stop Sim" else "Simulate"', '"Hentikan" else "Simulasi"').replace('"Rerouting... · ', '"Cari rute ulang... · ')
# Peta baru dibuat saat layar dibuka: paksa gambar ulang garis rute.
s = s.replace('        _binding = null', '        glider?.cancel()\n        drawnRoute = null\n        routeOverlay = null\n        markersOverlay = null\n        _binding = null', 1)
f.write_text(s)

# Kirim ke band lebih sering, jeda buatan diperkecil (SPP sudah punya kendali alir).
edit('BandConstants.kt', [('STREAM_INTERVAL_MS = 1_500L', 'STREAM_INTERVAL_MS = 500L'),
    ('MAP_REFRESH_METERS = 25f', 'MAP_REFRESH_METERS = 10f'),
    ('MAP_REFRESH_HEADING_DEGREES = 15f', 'MAP_REFRESH_HEADING_DEGREES = 8f')])
edit('service/MiBandNavStreamer.kt', [('Thread.sleep(140)', 'Thread.sleep(40)'),
    ('Thread.sleep(110)', 'Thread.sleep(25)'), ('Thread.sleep(220)', 'Thread.sleep(80)')])

# Teks antarmuka.
for k in base.rglob('ui/*.kt'):
    t = k.read_text()
    for a, b in {'"Install / Update RPK"': '"Pasang aplikasi band"', '"Installing RPK..."': '"Memasang..."', '192x490': '212x520'}.items():
        t = t.replace(a, b)
    k.write_text(t)
for k in pathlib.Path('navil/android/app/src/main/res').rglob('*.xml'):
    k.write_text(k.read_text().replace('192x490', '212x520'))
