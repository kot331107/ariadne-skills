package com.ariadne.kmp

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.role
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

private data class Shortcut(
    val id: String,
    val title: String,
    val detail: String,
    val color: Color,
)

private data class ActivityItem(
    val id: String,
    val title: String,
    val body: String,
)

private val shortcuts = listOf(
    Shortcut("inbox", "Inbox", "8 unread", Color(0xFF4338CA)),
    Shortcut("calendar", "Calendar", "3 events", Color(0xFF22C55E)),
    Shortcut("notes", "Notes", "3 drafts", Color(0xFFF59E0B)),
    Shortcut("settings", "Settings", "Profile", Color(0xFFA855F7)),
)

private val activity = listOf(
    ActivityItem("1", "Welcome to Ariadne", "Fixture app for skill and UI testing."),
    ActivityItem("2", "Emulator check", "Confirm the Compose home screen renders on the Android emulator."),
    ActivityItem("3", "Argent flow", "Tap shortcuts and Depth increment to exercise gestures."),
    ActivityItem("4", "Depth checks", "Use Depth increment when validating interaction flows."),
    ActivityItem("5", "Shortcut taps", "Select Inbox or Calendar to confirm tile selection state."),
)

@Composable
fun HomeScreen() {
    var depth by remember { mutableIntStateOf(0) }
    var selected by remember { mutableStateOf<String?>(null) }

    Surface(modifier = Modifier.fillMaxSize()) {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .safeDrawingPadding()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 16.dp, vertical = 24.dp)
                .semantics { contentDescription = "Home desktop" },
            verticalArrangement = Arrangement.spacedBy(24.dp),
        ) {
            Column(
                modifier = Modifier.semantics { contentDescription = "Ariadne Skills header" },
                verticalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                Text(
                    text = "Ariadne Skills",
                    style = MaterialTheme.typography.headlineSmall,
                )
                Text(
                    text = "Compose Multiplatform fixture",
                    style = MaterialTheme.typography.labelMedium,
                    color = MaterialTheme.colorScheme.primary,
                )
                Text(
                    text = "Sample desktop content for KMP skill checks on emulator, device, and iOS simulator.",
                    style = MaterialTheme.typography.bodyMedium,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            }

            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text("Shortcuts", style = MaterialTheme.typography.titleMedium)
                shortcuts.chunked(2).forEach { row ->
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(10.dp),
                    ) {
                        row.forEach { item ->
                            val isSelected = selected == item.id
                            ShortcutTile(
                                item = item,
                                selected = isSelected,
                                onClick = { selected = item.id },
                                modifier = Modifier.weight(1f),
                            )
                        }
                        if (row.size == 1) {
                            Spacer(modifier = Modifier.weight(1f))
                        }
                    }
                }
                Text(
                    text = "Selected shortcut: ${selected ?: "none"}",
                    style = MaterialTheme.typography.bodySmall,
                    modifier = Modifier.semantics { contentDescription = "Selected shortcut" },
                )
            }

            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text("Depth", style = MaterialTheme.typography.titleMedium)
                Column(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(16.dp))
                        .background(MaterialTheme.colorScheme.surfaceVariant)
                        .clickable(
                            role = Role.Button,
                            onClick = { depth = DepthHelper.advanceDepth(depth) },
                        )
                        .semantics {
                            role = Role.Button
                            contentDescription = "Depth increment"
                        }
                        .padding(vertical = 24.dp, horizontal = 20.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                ) {
                    Text(
                        text = depth.toString(),
                        fontSize = 40.sp,
                        style = MaterialTheme.typography.displaySmall,
                        modifier = Modifier.semantics { contentDescription = "Depth value" },
                    )
                    Text(
                        text = "Tap Depth to go deeper",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
            }

            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text("Activity", style = MaterialTheme.typography.titleMedium)
                activity.forEach { item ->
                    Column(
                        modifier = Modifier
                            .fillMaxWidth()
                            .clip(RoundedCornerShape(16.dp))
                            .background(MaterialTheme.colorScheme.surfaceVariant)
                            .padding(14.dp)
                            .semantics { contentDescription = "${item.title}. ${item.body}" },
                        verticalArrangement = Arrangement.spacedBy(4.dp),
                    ) {
                        Text(item.title, style = MaterialTheme.typography.titleSmall)
                        Text(
                            item.body,
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                        )
                    }
                }
            }

            Spacer(modifier = Modifier.height(24.dp))
        }
    }
}

@Composable
private fun ShortcutTile(
    item: Shortcut,
    selected: Boolean,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
) {
    Column(
        modifier = modifier
            .clip(RoundedCornerShape(16.dp))
            .border(2.dp, item.color, RoundedCornerShape(16.dp))
            .background(
                if (selected) item.color.copy(alpha = 0.2f)
                else MaterialTheme.colorScheme.surface,
            )
            .clickable(role = Role.Button, onClick = onClick)
            .semantics {
                role = Role.Button
                contentDescription = "${item.title} shortcut"
                this.selected = selected
            }
            .padding(14.dp),
        verticalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        Box(
            modifier = Modifier
                .size(10.dp)
                .clip(CircleShape)
                .background(item.color),
        )
        Text(item.title, style = MaterialTheme.typography.titleSmall)
        Text(
            item.detail,
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
    }
}