package com.bandnav.android.service

import android.annotation.SuppressLint
import android.bluetooth.BluetoothAdapter
import android.bluetooth.BluetoothDevice
import android.bluetooth.BluetoothGatt
import android.bluetooth.BluetoothGattCallback
import android.bluetooth.BluetoothGattCharacteristic
import android.bluetooth.BluetoothGattDescriptor
import android.bluetooth.BluetoothProfile
import com.bandnav.android.BandNavApplication
import com.bandnav.android.protocol.MiWearProtocol
import java.util.UUID
import java.util.concurrent.CountDownLatch
import java.util.concurrent.Executors
import java.util.concurrent.LinkedBlockingQueue
import java.util.concurrent.Semaphore
import java.util.concurrent.TimeUnit

/**
 * Transport BLE V2 (FE95: 005E notify, 005F write), dipindahkan dari MiBandBLEManager.swift (Navil, MIT).
 * Nama kelas dan fungsinya sama dengan transport SPP lama agar pemakainya tidak berubah.
 */
internal class MiBandSppTransport {
    private fun uuid(short: String) = UUID.fromString("0000$short-0000-1000-8000-00805f9b34fb")

    private val frameQueue = LinkedBlockingQueue<MiWearProtocol.Frame>()
    private val writer = Executors.newSingleThreadExecutor()
    private val written = Semaphore(0)

    @Volatile private var gatt: BluetoothGatt? = null
    @Volatile private var tx: BluetoothGattCharacteristic? = null
    @Volatile private var mtu = 23
    private var rxBuffer = ByteArray(0)
    private var txSeq = 2

    @Volatile var autoAckEnabled: Boolean = false

    val isConnected: Boolean
        get() = gatt != null && tx != null

    @SuppressLint("MissingPermission")
    fun open(adapter: BluetoothAdapter, device: BluetoothDevice, onLog: (String) -> Unit) {
        close()
        adapter.cancelDiscovery()
        val ready = CountDownLatch(1)
        var error = "waktu habis"

        val callback = object : BluetoothGattCallback() {
            override fun onConnectionStateChange(g: BluetoothGatt, status: Int, newState: Int) {
                if (newState == BluetoothProfile.STATE_CONNECTED) {
                    if (!g.requestMtu(247)) g.discoverServices()
                } else if (newState == BluetoothProfile.STATE_DISCONNECTED) {
                    error = "terputus (status=$status)"
                    onLog("BLE: $error")
                    if (gatt === g) tx = null
                    written.release()
                    ready.countDown()
                }
            }

            override fun onMtuChanged(g: BluetoothGatt, value: Int, status: Int) {
                if (status == BluetoothGatt.GATT_SUCCESS) mtu = value
                g.discoverServices()
            }

            override fun onServicesDiscovered(g: BluetoothGatt, status: Int) {
                val service = g.getService(uuid("fe95"))
                val rx = service?.getCharacteristic(uuid("005e"))
                val out = service?.getCharacteristic(uuid("005f"))
                val cccd = rx?.getDescriptor(uuid("2902"))
                if (rx == null || out == null || cccd == null) {
                    error = "layanan band tidak ditemukan: " +
                        g.services.joinToString { s ->
                            s.uuid.toString().substring(4, 8) + "[" +
                                s.characteristics.joinToString(",") { it.uuid.toString().substring(4, 8) } + "]"
                        }
                    ready.countDown()
                    return
                }
                tx = out
                g.setCharacteristicNotification(rx, true)
                @Suppress("DEPRECATION")
                run {
                    cccd.value = BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE
                    g.writeDescriptor(cccd)
                }
            }

            override fun onDescriptorWrite(g: BluetoothGatt, d: BluetoothGattDescriptor, status: Int) {
                if (status == BluetoothGatt.GATT_SUCCESS) error = "" else error = "notifikasi ditolak ($status)"
                ready.countDown()
            }

            override fun onCharacteristicWrite(g: BluetoothGatt, c: BluetoothGattCharacteristic, status: Int) {
                written.release()
            }

            @Deprecated("Deprecated in Java")
            override fun onCharacteristicChanged(g: BluetoothGatt, c: BluetoothGattCharacteristic) {
                @Suppress("DEPRECATION")
                val chunk = c.value ?: return
                val (frames, tail) = MiWearProtocol.parseFrames(rxBuffer + chunk)
                rxBuffer = tail
                for (f in frames) {
                    if (f.type == MiWearProtocol.PKT_DATA && autoAckEnabled) {
                        // Jangan menunggu di thread callback: bisa macet.
                        enqueue(MiWearProtocol.encodeAck(f.seq))
                    }
                    frameQueue.offer(f)
                }
            }
        }

        onLog("BLE: menyambung...")
        gatt = device.connectGatt(BandNavApplication.context, false, callback, BluetoothDevice.TRANSPORT_LE)
        val done = ready.await(15, TimeUnit.SECONDS)
        if (!done || error.isNotEmpty()) {
            close()
            throw java.io.IOException("BLE $error")
        }
        txSeq = 2
    }

    fun nextSeq(): Int {
        val s = txSeq and 0xFF
        txSeq = (txSeq + 1) and 0xFF
        return s
    }

    @SuppressLint("MissingPermission")
    private fun enqueue(bytes: ByteArray) = writer.submit(Runnable {
        val size = (mtu - 3).coerceAtLeast(20)
        var offset = 0
        while (offset < bytes.size) {
            val g = gatt ?: return@Runnable
            val c = tx ?: return@Runnable
            val part = bytes.copyOfRange(offset, minOf(offset + size, bytes.size))
            written.drainPermits()
            var accepted = false
            var tries = 0
            while (!accepted && tries++ < 100) {
                @Suppress("DEPRECATION")
                run {
                    c.writeType =
                        if (c.properties and BluetoothGattCharacteristic.PROPERTY_WRITE_NO_RESPONSE != 0)
                            BluetoothGattCharacteristic.WRITE_TYPE_NO_RESPONSE
                        else BluetoothGattCharacteristic.WRITE_TYPE_DEFAULT
                    c.value = part
                    accepted = g.writeCharacteristic(c)
                }
                if (!accepted) Thread.sleep(10)
            }
            if (!accepted) return@Runnable
            written.tryAcquire(2, TimeUnit.SECONDS)
            offset += part.size
        }
    })

    fun writeRaw(bytes: ByteArray) {
        enqueue(bytes).get()
    }

    fun sendEncrypted(keys: MiWearProtocol.SessionKeys, plainPayload: ByteArray) {
        writeRaw(
            MiWearProtocol.encodeDataFrame(
                seq = nextSeq(),
                channel = MiWearProtocol.CH_PB,
                opcode = MiWearProtocol.OP_ENCRYPTED,
                payload = MiWearProtocol.aes128Ctr(keys.encKey, plainPayload)
            )
        )
    }

    fun readNextFrame(timeoutMs: Long): MiWearProtocol.Frame? =
        frameQueue.poll(timeoutMs, TimeUnit.MILLISECONDS)

    fun readNextDataFrame(timeoutMs: Long, onLog: (String) -> Unit): MiWearProtocol.DataPayload? {
        val deadline = System.currentTimeMillis() + timeoutMs
        while (System.currentTimeMillis() < deadline) {
            val remaining = (deadline - System.currentTimeMillis()).coerceAtLeast(100)
            val frame = readNextFrame(remaining) ?: return null
            if (frame.type == MiWearProtocol.PKT_ACK) continue
            if (frame.type == MiWearProtocol.PKT_DATA) {
                if (!autoAckEnabled) writeRaw(MiWearProtocol.encodeAck(frame.seq))
                MiWearProtocol.unpackData(frame.body)?.let { return it }
            } else {
                onLog("BLE: lewati frame type=${frame.type}")
            }
        }
        return null
    }

    @SuppressLint("MissingPermission")
    fun close() {
        autoAckEnabled = false
        val g = gatt
        gatt = null
        tx = null
        mtu = 23
        rxBuffer = ByteArray(0)
        frameQueue.clear()
        // close() tanpa disconnect paksa: hanya melepas klien milik aplikasi ini.
        runCatching { g?.disconnect() }
        runCatching { g?.close() }
    }
}
