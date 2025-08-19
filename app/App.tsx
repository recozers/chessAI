import React, { useState } from 'react';
import { Button, Platform, SafeAreaView, ScrollView, StyleSheet, Text, View } from 'react-native';
import * as ImagePicker from 'expo-image-picker';

// Change this to your machine's LAN IP when testing on a device
const SERVER_URL = 'http://localhost:8000';

export default function App() {
  const [busy, setBusy] = useState(false);
  const [resultText, setResultText] = useState<string>('');
  const [highlight, setHighlight] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const pickImage = async () => {
    setError(null);
    setResultText('');
    setHighlight(null);

    const { status } = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (status !== 'granted') {
      setError('Permission to access photo library is required.');
      return;
    }

    const res = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ImagePicker.MediaTypeOptions.Images,
      quality: 0.8,
      allowsEditing: false,
    });

    if (res.canceled || !res.assets || res.assets.length === 0) return;

    const asset = res.assets[0];
    if (!asset.uri) {
      setError('No image URI found.');
      return;
    }

    await analyze(asset.uri);
  };

  const analyze = async (uri: string) => {
    setBusy(true);
    try {
      const form = new FormData();
      form.append('file', {
        uri,
        name: 'board.jpg',
        type: 'image/jpeg',
      } as any);

      const resp = await fetch(`${SERVER_URL}/analyze?turn=white`, {
        method: 'POST',
        headers: {
          'Accept': 'application/json',
          // NOTE: Do not set content-type manually for multipart; let fetch set it including boundary
        },
        body: form,
      });

      const text = await resp.text();
      if (!resp.ok) {
        setError(`HTTP ${resp.status}: ${text}`);
        setResultText('');
        setHighlight(null);
        return;
      }

      setResultText(text);
      try {
        const js = JSON.parse(text);
        if (js && js.bestMove) setHighlight(js.bestMove);
      } catch { /* ignore */ }
    } catch (e: any) {
      setError(String(e?.message || e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.title}>Chessboard MVP</Text>
        <Text style={styles.subtitle}>Photo → FEN → Stockfish</Text>
      </View>

      <View style={styles.actions}>
        <Button title={busy ? 'Working…' : 'Pick image'} onPress={pickImage} disabled={busy} />
      </View>

      {highlight && (
        <View style={styles.highlightBox}>
          <Text style={styles.highlightLabel}>Best move:</Text>
          <Text style={styles.highlightValue}>{highlight}</Text>
        </View>
      )}

      {error && (
        <View style={styles.errorBox}>
          <Text style={styles.errorText}>{error}</Text>
        </View>
      )}

      <ScrollView style={styles.output} contentContainerStyle={{ paddingBottom: 48 }}>
        <Text style={styles.mono}>{resultText || 'Response JSON will appear here.'}</Text>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#fff' },
  header: { paddingTop: 16, paddingHorizontal: 16 },
  title: { fontSize: 22, fontWeight: '600' },
  subtitle: { marginTop: 2, color: '#666' },
  actions: { padding: 16 },
  output: { flex: 1, paddingHorizontal: 16 },
  mono: {
    fontFamily: Platform.select({ ios: 'Menlo', android: 'monospace', default: 'monospace' }),
    fontSize: 12,
    color: '#222',
  },
  highlightBox: {
    marginHorizontal: 16,
    padding: 12,
    backgroundColor: '#f5f7ff',
    borderRadius: 8,
    borderColor: '#dfe6ff',
    borderWidth: 1,
  },
  highlightLabel: { fontWeight: '600', color: '#334' },
  highlightValue: { fontWeight: '700', fontSize: 18, marginTop: 4 },
  errorBox: {
    marginHorizontal: 16,
    padding: 12,
    backgroundColor: '#fff5f5',
    borderRadius: 8,
    borderColor: '#ffd6d6',
    borderWidth: 1,
    marginTop: 8,
  },
  errorText: { color: '#c00' },
});

