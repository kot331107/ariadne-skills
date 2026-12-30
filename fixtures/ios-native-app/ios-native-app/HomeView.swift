import SwiftUI

private struct Shortcut: Identifiable {
    let id: String
    let title: String
    let detail: String
    let color: Color
}

private struct ActivityItem: Identifiable {
    let id: String
    let title: String
    let body: String
}

private let shortcuts: [Shortcut] = [
    Shortcut(id: "inbox", title: "Inbox", detail: "7 unread", color: Color(red: 0.26, green: 0.22, blue: 0.79)),
    Shortcut(id: "calendar", title: "Calendar", detail: "2 events", color: Color(red: 0.13, green: 0.77, blue: 0.37)),
    Shortcut(id: "notes", title: "Notes", detail: "4 drafts", color: Color(red: 0.96, green: 0.62, blue: 0.04)),
    Shortcut(id: "settings", title: "Settings", detail: "Preferences", color: Color(red: 0.66, green: 0.33, blue: 0.97)),
]

private let activity: [ActivityItem] = [
    ActivityItem(id: "1", title: "Welcome to Ariadne", body: "Fixture app for skill and UI testing."),
    ActivityItem(id: "2", title: "Simulator check", body: "Confirm the SwiftUI home screen renders on the iOS simulator."),
    ActivityItem(id: "3", title: "Argent flow", body: "Tap shortcuts and Depth increment to exercise gestures."),
    ActivityItem(id: "4", title: "Depth checks", body: "Use Depth increment when validating interaction flows."),
    ActivityItem(id: "5", title: "Shortcut taps", body: "Select Inbox or Calendar to confirm tile selection state."),
]

struct HomeView: View {
    @State private var depth = 0
    @State private var selected: String?

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 24) {
                headerSection
                shortcutsSection
                depthSection
                activitySection
            }
            .padding(.horizontal, 18)
            .padding(.vertical, 24)
        }
        .accessibilityElement(children: .contain)
        .accessibilityLabel("Home desktop")
    }

    private var headerSection: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text("Ariadne Skills")
                .font(.title2.weight(.semibold))
            Text("Native development fixture")
                .font(.subheadline)
                .foregroundStyle(.tint)
            Text("Sample desktop content for native iOS skill checks on simulator and device.")
                .font(.body)
                .foregroundStyle(.secondary)
        }
        .accessibilityElement(children: .combine)
        .accessibilityLabel("Ariadne Skills header")
    }

    private var shortcutsSection: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("Shortcuts")
                .font(.headline)
            LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 10) {
                ForEach(shortcuts) { item in
                    ShortcutTile(
                        item: item,
                        selected: selected == item.id,
                        onTap: { selected = item.id }
                    )
                }
            }
            Text("Selected shortcut: \(selected ?? "none")")
                .font(.caption)
                .accessibilityLabel("Selected shortcut")
        }
    }

    private var depthSection: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("Depth")
                .font(.headline)
            VStack(spacing: 8) {
                Text("\(depth)")
                    .font(.system(size: 40, weight: .regular))
                    .accessibilityLabel("Depth value")
                    .accessibilityValue(Text("\(depth)"))
                Button("Tap Depth to go deeper") {
                    depth = DepthHelper.advanceDepth(depth)
                }
                .font(.caption)
                .accessibilityLabel("Depth increment")
            }
            .frame(maxWidth: .infinity)
            .padding(.vertical, 24)
            .padding(.horizontal, 20)
            .background(Color(.secondarySystemBackground))
            .clipShape(RoundedRectangle(cornerRadius: 16))
        }
    }

    private var activitySection: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("Activity")
                .font(.headline)
            ForEach(activity) { item in
                VStack(alignment: .leading, spacing: 4) {
                    Text(item.title)
                        .font(.subheadline.weight(.semibold))
                    Text(item.body)
                        .font(.caption)
                        .foregroundStyle(.secondary)
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(14)
                .background(Color(.secondarySystemBackground))
                .clipShape(RoundedRectangle(cornerRadius: 16))
                .accessibilityElement(children: .combine)
                .accessibilityLabel("\(item.title). \(item.body)")
            }
        }
    }
}

private struct ShortcutTile: View {
    let item: Shortcut
    let selected: Bool
    let onTap: () -> Void

    var body: some View {
        Button(action: onTap) {
            VStack(alignment: .leading, spacing: 6) {
                Circle()
                    .fill(item.color)
                    .frame(width: 10, height: 10)
                Text(item.title)
                    .font(.subheadline.weight(.semibold))
                Text(item.detail)
                    .font(.caption)
                    .foregroundStyle(.secondary)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(14)
            .background(selected ? item.color.opacity(0.2) : Color(.systemBackground))
            .overlay(
                RoundedRectangle(cornerRadius: 16)
                    .stroke(item.color, lineWidth: 2)
            )
            .clipShape(RoundedRectangle(cornerRadius: 16))
        }
        .buttonStyle(.plain)
        .accessibilityLabel("\(item.title) shortcut")
        .accessibilityAddTraits(selected ? [.isButton, .isSelected] : .isButton)
    }
}