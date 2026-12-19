import { useState } from 'react';
import {
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { Image } from 'expo-image';
import { SafeAreaView } from 'react-native-safe-area-context';

import { advanceDepth } from '../lib/depth';

const logo = require('../../assets/images/ariadne-skills.jpg');

const SHORTCUTS = [
  { id: 'inbox', title: 'Inbox', detail: '8 unread', color: '#4F46E5' },
  { id: 'calendar', title: 'Calendar', detail: 'Today', color: '#22C55E' },
  { id: 'notes', title: 'Notes', detail: 'Drafts', color: '#F59E0B' },
  { id: 'settings', title: 'Settings', detail: 'Account', color: '#A855F7' },
] as const;

const ACTIVITY = [
  { id: '1', title: 'Welcome to Ariadne', body: 'Fixture app for skill and UI testing.' },
  { id: '2', title: 'Simulator check', body: 'Verify iOS and Android both render this screen.' },
  { id: '3', title: 'Argent flow', body: 'Tap shortcuts and Depth increment to exercise gestures.' },
  { id: '4', title: 'Depth checks', body: 'Use Depth increment when validating interaction flows.' },
  { id: '5', title: 'Shortcut taps', body: 'Select Inbox or Calendar to confirm tile selection state.' },
] as const;

export default function Index() {
  const [depth, setDepth] = useState(0);
  const [selected, setSelected] = useState<string | null>(null);

  return (
    <SafeAreaView style={styles.safe} edges={['top', 'bottom']}>
      <ScrollView
        contentContainerStyle={styles.content}
        accessibilityLabel="Home desktop"
      >
        <View style={styles.header} accessibilityLabel="Ariadne Skills header">
          <Image
            source={logo}
            style={styles.logo}
            contentFit="cover"
            accessibilityLabel="Ariadne Skills logo"
          />
          <Text style={styles.eyebrow}>Development fixture</Text>
          <Text style={styles.subtitle}>
            Sample desktop content for development build checks on simulator and emulator.
          </Text>
        </View>

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Shortcuts</Text>
          <View style={styles.grid}>
            {SHORTCUTS.map((item) => {
              const isSelected = selected === item.id;
              return (
                <Pressable
                  key={item.id}
                  accessibilityRole="button"
                  accessibilityLabel={`${item.title} shortcut`}
                  accessibilityState={{ selected: isSelected }}
                  onPress={() => setSelected(item.id)}
                  style={[
                    styles.tile,
                    { borderColor: item.color },
                    isSelected && { backgroundColor: `${item.color}33` },
                  ]}
                >
                  <View style={[styles.dot, { backgroundColor: item.color }]} />
                  <Text style={styles.tileTitle}>{item.title}</Text>
                  <Text style={styles.tileDetail}>{item.detail}</Text>
                </Pressable>
              );
            })}
          </View>
          <Text style={styles.selection} accessibilityLabel="Selected shortcut">
            Selected shortcut: {selected ?? 'none'}
          </Text>
        </View>

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Depth</Text>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Depth increment"
            onPress={() => setDepth((value) => advanceDepth(value))}
            style={styles.counterButton}
          >
            <Text style={styles.counterValue} accessibilityLabel="Depth value">
              {depth}
            </Text>
            <Text style={styles.counterHint}>Tap Depth to go deeper</Text>
          </Pressable>
        </View>

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Activity</Text>
          {ACTIVITY.map((item) => (
            <View
              key={item.id}
              style={styles.card}
              accessibilityLabel={`${item.title}. ${item.body}`}
            >
              <Text style={styles.cardTitle}>{item.title}</Text>
              <Text style={styles.cardBody}>{item.body}</Text>
            </View>
          ))}
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: {
    flex: 1,
    backgroundColor: '#0B1220',
  },
  content: {
    paddingHorizontal: 22,
    paddingBottom: 36,
    gap: 30,
  },
  header: {
    gap: 8,
    paddingTop: 8,
  },
  logo: {
    width: '100%',
    aspectRatio: 1024 / 682,
    borderRadius: 16,
    marginBottom: 8,
    backgroundColor: '#0B0F14',
  },
  eyebrow: {
    color: '#93C5FD',
    fontSize: 13,
    fontWeight: '600',
    letterSpacing: 0.4,
    textTransform: 'uppercase',
  },
  subtitle: {
    color: '#9CA3AF',
    fontSize: 15,
    lineHeight: 22,
  },
  section: {
    gap: 14,
  },
  sectionTitle: {
    color: '#E5E7EB',
    fontSize: 18,
    fontWeight: '600',
  },
  grid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 12,
  },
  tile: {
    width: '47%',
    flexGrow: 1,
    minWidth: 140,
    borderRadius: 12,
    borderWidth: 1,
    backgroundColor: '#1F2937',
    padding: 14,
    gap: 6,
  },
  dot: {
    width: 10,
    height: 10,
    borderRadius: 5,
    marginBottom: 4,
  },
  tileTitle: {
    color: '#F3F4F6',
    fontSize: 16,
    fontWeight: '600',
  },
  tileDetail: {
    color: '#9CA3AF',
    fontSize: 13,
  },
  selection: {
    color: '#D1D5DB',
    fontSize: 14,
  },
  counterButton: {
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: '#1F2937',
    borderRadius: 16,
    borderWidth: 1,
    borderColor: '#4B5563',
    paddingVertical: 24,
    gap: 6,
  },
  counterValue: {
    color: '#FFFFFF',
    fontSize: 40,
    fontWeight: '700',
  },
  counterHint: {
    color: '#9CA3AF',
    fontSize: 13,
  },
  card: {
    backgroundColor: '#1F2937',
    borderRadius: 14,
    borderWidth: 1,
    borderColor: '#6B7280',
    padding: 14,
    gap: 4,
  },
  cardTitle: {
    color: '#F3F4F6',
    fontSize: 16,
    fontWeight: '600',
  },
  cardBody: {
    color: '#9CA3AF',
    fontSize: 14,
    lineHeight: 20,
  },
});
