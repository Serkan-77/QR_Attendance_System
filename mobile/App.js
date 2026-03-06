import { registerRootComponent } from 'expo';
import React, { useState, useRef } from 'react';
import {
  StyleSheet, Text, View, TextInput, TouchableOpacity,
  Alert, ActivityIndicator, SafeAreaView, StatusBar,
  FlatList, KeyboardAvoidingView, Platform, PanResponder,
} from 'react-native';
import { CameraView, useCameraPermissions } from 'expo-camera';

// ─── CHANGE THIS to your computer's local IP address ─────────────────────────
// Run `ipconfig` on Windows → look for IPv4 Address
// Example: 'http://192.168.1.42:8000'
const API_BASE_URL = 'http://192.168.6.102:8000';
// ─────────────────────────────────────────────────────────────────────────────

const C = {
  bg:          '#08080F',
  surface:     '#100F1C',
  surface2:    '#1A1830',
  border:      '#2A2845',
  purple:      '#7C3AED',
  purpleLight: '#A78BFA',
  purpleDim:   '#2E1065',
  text:        '#EDE9FE',
  textDim:     '#8B8BAD',
  green:       '#10B981',
  red:         '#EF4444',
};

function App() {
  // screen: 'home' | 'scanning' | 'attendance'
  const [screen, setScreen]         = useState('home');
  const [studentNumber, setStudentNumber] = useState('');
  const [loading, setLoading]       = useState(false);
  const [attendance, setAttendance] = useState(null);

  const [permission, requestPermission] = useCameraPermissions();
  const hasScanned = useRef(false);

  // ── Pinch-to-zoom ────────────────────────────────────────────────────────
  const [zoom, setZoom] = useState(0);
  const pinch = useRef({ distance: null, zoom: 0 });

  function getTouchDistance(touches) {
    const dx = touches[0].pageX - touches[1].pageX;
    const dy = touches[0].pageY - touches[1].pageY;
    return Math.sqrt(dx * dx + dy * dy);
  }

  const panResponder = PanResponder.create({
    onStartShouldSetPanResponder: (e) => e.nativeEvent.touches.length === 2,
    onMoveShouldSetPanResponder:  (e) => e.nativeEvent.touches.length === 2,
    onPanResponderGrant: (e) => {
      if (e.nativeEvent.touches.length === 2) {
        pinch.current.distance = getTouchDistance(e.nativeEvent.touches);
        pinch.current.zoom = zoom;
      }
    },
    onPanResponderMove: (e) => {
      if (e.nativeEvent.touches.length === 2 && pinch.current.distance) {
        const newDist  = getTouchDistance(e.nativeEvent.touches);
        const scale    = newDist / pinch.current.distance;
        const newZoom  = Math.max(0, Math.min(1, pinch.current.zoom + (scale - 1) * 0.4));
        setZoom(newZoom);
      }
    },
    onPanResponderRelease: () => { pinch.current.distance = null; },
  });

  // ── Open camera ─────────────────────────────────────────────────────────
  function openScanner() {
    if (!studentNumber.trim()) {
      Alert.alert('Missing', 'Enter your student number first.');
      return;
    }
    if (!permission?.granted) { requestPermission(); return; }
    hasScanned.current = false;
    setScreen('scanning');
  }

  // ── Load attendance history ──────────────────────────────────────────────
  async function loadAttendance() {
    if (!studentNumber.trim()) {
      Alert.alert('Missing', 'Enter your student number first.');
      return;
    }
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE_URL}/student/${studentNumber.trim()}/attendance`);
      if (!res.ok) { Alert.alert('Not Found', 'Student not found.'); return; }
      const data = await res.json();
      setAttendance(data);
      setScreen('attendance');
    } catch {
      Alert.alert('Error', 'Could not reach the server. Check your IP address.');
    } finally {
      setLoading(false);
    }
  }

  // ── QR scanned ──────────────────────────────────────────────────────────
  async function handleBarCodeScanned({ data }) {
    if (hasScanned.current) return;
    hasScanned.current = true;
    setScreen('home');
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE_URL}/scan`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ student_number: studentNumber.trim(), qr_data: data }),
      });
      const result = await res.json();
      Alert.alert(
        result.success ? 'Attendance Recorded' : 'Failed',
        result.message
      );
    } catch {
      Alert.alert('Connection Error', 'Could not reach the server.\n\nCheck API_BASE_URL in App.js.');
    } finally {
      setLoading(false);
    }
  }

  // ── Loading overlay ──────────────────────────────────────────────────────
  if (loading) {
    return (
      <View style={s.centered}>
        <ActivityIndicator size="large" color={C.purple} />
        <Text style={s.loadingText}>Please wait…</Text>
      </View>
    );
  }

  // ── Camera screen ────────────────────────────────────────────────────────
  if (screen === 'scanning') {
    return (
      <View style={s.full} {...panResponder.panHandlers}>
        <StatusBar barStyle="light-content" />
        <CameraView
          style={StyleSheet.absoluteFillObject}
          onBarcodeScanned={handleBarCodeScanned}
          barcodeScannerSettings={{ barcodeTypes: ['qr'] }}
          zoom={zoom}
        />
        <View style={s.scanOverlay}>
          <View style={s.scanBox} />
          <Text style={s.scanHint}>Align QR code inside the box</Text>

          {/* Zoom indicator */}
          <View style={s.zoomBar}>
            <TouchableOpacity style={s.zoomBtn} onPress={() => setZoom(v => Math.max(0, v - 0.1))}>
              <Text style={s.zoomBtnText}>−</Text>
            </TouchableOpacity>
            <View style={s.zoomTrack}>
              <View style={[s.zoomFill, { width: `${Math.round(zoom * 100)}%` }]} />
            </View>
            <TouchableOpacity style={s.zoomBtn} onPress={() => setZoom(v => Math.min(1, v + 0.1))}>
              <Text style={s.zoomBtnText}>+</Text>
            </TouchableOpacity>
            <Text style={s.zoomLabel}>{Math.round(zoom * 10)}x</Text>
          </View>

          <TouchableOpacity style={s.cancelBtn} onPress={() => { setScreen('home'); setZoom(0); }}>
            <Text style={s.cancelBtnText}>Cancel</Text>
          </TouchableOpacity>
        </View>
      </View>
    );
  }

  // ── Attendance history screen ────────────────────────────────────────────
  if (screen === 'attendance') {
    return (
      <SafeAreaView style={s.safe}>
        <StatusBar barStyle="light-content" backgroundColor={C.bg} />
        <View style={s.screenHeader}>
          <TouchableOpacity onPress={() => setScreen('home')}>
            <Text style={s.backBtn}>← Back</Text>
          </TouchableOpacity>
          <Text style={s.screenTitle}>My Attendance</Text>
        </View>

        {attendance && (
          <View style={s.studentBadge}>
            <Text style={s.studentBadgeName}>{attendance.student.name}</Text>
            <Text style={s.studentBadgeNo}>#{attendance.student.student_number}</Text>
          </View>
        )}

        {attendance?.records?.length === 0 ? (
          <View style={s.centered}>
            <Text style={s.emptyText}>No attendance records found.</Text>
          </View>
        ) : (
          <FlatList
            data={attendance?.records}
            keyExtractor={item => String(item.id)}
            contentContainerStyle={{ padding: 16 }}
            renderItem={({ item }) => (
              <View style={s.recordCard}>
                <View style={s.recordLeft}>
                  <Text style={s.recordCourse}>{item.course_name}</Text>
                  <Text style={s.recordCode}>{item.course_code}</Text>
                  <Text style={s.recordTime}>{item.scanned_at}</Text>
                </View>
                <View style={s.statusBadge}>
                  <Text style={s.statusText}>{item.status}</Text>
                </View>
              </View>
            )}
          />
        )}
      </SafeAreaView>
    );
  }

  // ── Home screen ──────────────────────────────────────────────────────────
  return (
    <SafeAreaView style={s.safe}>
      <StatusBar barStyle="light-content" backgroundColor={C.bg} />
      <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : undefined} style={s.flex}>
        <View style={s.content}>

          <View style={s.logoRow}>
            <View style={s.logoDot} />
            <Text style={s.logoText}>QR Attendance</Text>
          </View>

          <Text style={s.title}>Sign Attendance</Text>
          <Text style={s.subtitle}>Enter your student number and scan the QR code shown by your teacher.</Text>

          <Text style={s.label}>Student Number</Text>
          <TextInput
            style={s.input}
            value={studentNumber}
            onChangeText={setStudentNumber}
            placeholder="e.g.  1001"
            placeholderTextColor={C.textDim}
            keyboardType="numeric"
            returnKeyType="done"
            autoCorrect={false}
          />

          <TouchableOpacity style={s.primaryBtn} onPress={openScanner}>
            <Text style={s.primaryBtnText}>Scan QR Code</Text>
          </TouchableOpacity>

          <TouchableOpacity style={s.secondaryBtn} onPress={loadAttendance}>
            <Text style={s.secondaryBtnText}>View My Attendance</Text>
          </TouchableOpacity>

        </View>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const s = StyleSheet.create({
  flex: { flex: 1 },
  full: { flex: 1 },
  safe: { flex: 1, backgroundColor: C.bg },

  centered: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: C.bg,
  },
  loadingText: { marginTop: 14, fontSize: 15, color: C.textDim },

  // ── Camera ─────────────────────────────────────────────────────────────
  scanOverlay: {
    ...StyleSheet.absoluteFillObject,
    justifyContent: 'center',
    alignItems: 'center',
  },
  scanBox: {
    width: 230, height: 230,
    borderWidth: 2.5,
    borderColor: C.purpleLight,
    borderRadius: 14,
    marginBottom: 20,
    shadowColor: C.purple,
    shadowOpacity: 0.6,
    shadowRadius: 20,
  },
  scanHint: {
    color: '#fff',
    fontSize: 15,
    marginBottom: 36,
    textShadowColor: 'rgba(0,0,0,0.8)',
    textShadowOffset: { width: 0, height: 1 },
    textShadowRadius: 4,
  },
  cancelBtn: {
    backgroundColor: 'rgba(239,68,68,0.85)',
    paddingHorizontal: 32,
    paddingVertical: 13,
    borderRadius: 10,
  },
  cancelBtnText: { color: '#fff', fontSize: 16, fontWeight: '600' },

  // ── Zoom controls ──────────────────────────────────────────────────────
  zoomBar: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: 'rgba(0,0,0,0.55)',
    borderRadius: 30,
    paddingVertical: 8,
    paddingHorizontal: 14,
    marginBottom: 20,
    gap: 10,
  },
  zoomBtn: {
    width: 30, height: 30,
    borderRadius: 15,
    backgroundColor: 'rgba(124,58,237,0.7)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  zoomBtnText: { color: '#fff', fontSize: 20, fontWeight: '700', lineHeight: 24 },
  zoomTrack: {
    flex: 1,
    height: 4,
    backgroundColor: 'rgba(255,255,255,0.2)',
    borderRadius: 2,
    overflow: 'hidden',
  },
  zoomFill: {
    height: '100%',
    backgroundColor: C.purpleLight,
    borderRadius: 2,
  },
  zoomLabel: {
    color: '#fff',
    fontSize: 13,
    fontWeight: '700',
    width: 26,
    textAlign: 'right',
  },

  // ── Home ───────────────────────────────────────────────────────────────
  content: {
    flex: 1,
    paddingHorizontal: 24,
    paddingTop: 48,
  },
  logoRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 36,
    gap: 8,
  },
  logoDot: {
    width: 10, height: 10,
    borderRadius: 3,
    backgroundColor: C.purple,
  },
  logoText: {
    fontSize: 13,
    fontWeight: '700',
    color: C.purpleLight,
    letterSpacing: 1.2,
    textTransform: 'uppercase',
  },
  title: {
    fontSize: 32,
    fontWeight: '800',
    color: C.text,
    marginBottom: 8,
  },
  subtitle: {
    fontSize: 15,
    color: C.textDim,
    lineHeight: 22,
    marginBottom: 36,
  },
  label: {
    fontSize: 13,
    fontWeight: '600',
    color: C.textDim,
    marginBottom: 7,
    textTransform: 'uppercase',
    letterSpacing: 0.5,
  },
  input: {
    backgroundColor: C.surface,
    borderWidth: 1.5,
    borderColor: C.border,
    borderRadius: 12,
    paddingHorizontal: 16,
    paddingVertical: 15,
    fontSize: 18,
    color: C.text,
    marginBottom: 20,
  },
  primaryBtn: {
    backgroundColor: C.purple,
    paddingVertical: 16,
    borderRadius: 12,
    alignItems: 'center',
    marginBottom: 12,
    shadowColor: C.purple,
    shadowOpacity: 0.4,
    shadowRadius: 12,
    shadowOffset: { width: 0, height: 4 },
    elevation: 6,
  },
  primaryBtnText: { color: '#fff', fontSize: 17, fontWeight: '700' },
  secondaryBtn: {
    borderWidth: 1.5,
    borderColor: C.border,
    paddingVertical: 14,
    borderRadius: 12,
    alignItems: 'center',
    backgroundColor: C.surface,
  },
  secondaryBtnText: { color: C.purpleLight, fontSize: 16, fontWeight: '600' },

  // ── Attendance screen ──────────────────────────────────────────────────
  screenHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 20,
    paddingVertical: 14,
    borderBottomWidth: 1,
    borderBottomColor: C.border,
    gap: 14,
  },
  backBtn: { color: C.purpleLight, fontSize: 16, fontWeight: '600' },
  screenTitle: { color: C.text, fontSize: 18, fontWeight: '700' },
  studentBadge: {
    margin: 16,
    backgroundColor: C.surface,
    borderWidth: 1,
    borderColor: C.border,
    borderRadius: 12,
    padding: 16,
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  studentBadgeName: { color: C.text, fontSize: 16, fontWeight: '700' },
  studentBadgeNo: {
    color: C.purpleLight,
    fontSize: 14,
    fontWeight: '600',
    backgroundColor: C.purpleDim,
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 20,
  },
  recordCard: {
    backgroundColor: C.surface,
    borderWidth: 1,
    borderColor: C.border,
    borderRadius: 12,
    padding: 16,
    marginBottom: 10,
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  recordLeft: { flex: 1 },
  recordCourse: { color: C.text, fontSize: 15, fontWeight: '700', marginBottom: 3 },
  recordCode: { color: C.textDim, fontSize: 13, marginBottom: 4 },
  recordTime: { color: C.textDim, fontSize: 12 },
  statusBadge: {
    backgroundColor: 'rgba(16,185,129,0.15)',
    borderWidth: 1,
    borderColor: 'rgba(16,185,129,0.3)',
    borderRadius: 20,
    paddingHorizontal: 10,
    paddingVertical: 4,
  },
  statusText: { color: C.green, fontSize: 12, fontWeight: '700' },
  emptyText: { color: C.textDim, fontSize: 15 },
});

registerRootComponent(App);
