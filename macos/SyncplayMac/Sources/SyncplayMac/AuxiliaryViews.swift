import SwiftUI

struct StreamURLSheetView: View {
    @Environment(\.dismiss) private var dismiss
    @State private var urlText = ""
    let onOpen: (String) -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            Text("Open Stream URL")
                .font(.headline)
            TextField("https://…", text: $urlText)
                .textFieldStyle(.roundedBorder)
                .frame(width: 340)
                .onSubmit(submit)
            HStack {
                Spacer()
                Button("Cancel", role: .cancel) { dismiss() }
                Button("Open", action: submit)
                    .buttonStyle(.borderedProminent)
                    .disabled(urlText.trimmingCharacters(in: .whitespaces).isEmpty)
            }
        }
        .padding(20)
    }

    private func submit() {
        let trimmed = urlText.trimmingCharacters(in: .whitespaces)
        guard !trimmed.isEmpty else { return }
        onOpen(trimmed)
        dismiss()
    }
}

struct SeekSheetView: View {
    @Environment(\.dismiss) private var dismiss
    @State private var secondsText = "0"
    let onSeek: (Double) -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            Text("Seek to Position (seconds)")
                .font(.headline)
            TextField("Seconds", text: $secondsText)
                .textFieldStyle(.roundedBorder)
                .frame(width: 240)
                .onSubmit(submit)
            HStack {
                Spacer()
                Button("Cancel", role: .cancel) { dismiss() }
                Button("Seek", action: submit)
                    .buttonStyle(.borderedProminent)
            }
        }
        .padding(20)
    }

    private func submit() {
        if let val = Double(secondsText.trimmingCharacters(in: .whitespaces)) {
            onSeek(val)
        }
        dismiss()
    }
}
