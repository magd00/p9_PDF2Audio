import asyncio
import os.path
import threading
from tkinter import filedialog
import customtkinter as ctk
import edge_tts
import pdfplumber

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")


class PDF2Audio(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.file_path = None
        self.audio_path = None
        self.text_box = None
        self.file_name = None
        
        self.title("PDF2Audio - Convert PDF to Speech")
        self.geometry("800x700")
        
        # Set minimum size
        self.minsize(700, 600)
        
        self.create_widgets()

    def create_widgets(self):
        # Title
        self.title_l = ctk.CTkLabel(
            self,
            text="📄 PDF2Audio Converter",
            font=("Arial", 30, "bold")
        )
        self.title_l.pack(pady=15)

        # Subtitle
        self.subtitle_l = ctk.CTkLabel(
            self,
            text="Convert your PDF files to speech with one click",
            font=("Arial", 14),
            text_color="gray"
        )
        self.subtitle_l.pack(pady=5)

        # Select File Button
        self.select_btn = ctk.CTkButton(
            master=self,
            text="📁 Select PDF File",
            corner_radius=20,
            height=45,
            font=("Arial", 14, "bold"),
            command=self.start_converting
        )
        self.select_btn.pack(pady=20)

        # Status Label
        self.status_label = ctk.CTkLabel(
            self, 
            text="No file selected yet.",
            font=("Arial", 12, "italic"), 
            text_color="gray"
        )
        self.status_label.pack(pady=10)

        # Play Button
        self.play_btn = ctk.CTkButton(
            self, 
            text="▶ Play Audio",
            command=self.play_audio,
            font=("Arial", 14, "bold"),
            height=45,
            corner_radius=8,
            fg_color="#2ECC71",
            hover_color="#27AE60",
            state="disabled"
        )
        self.play_btn.pack(pady=10)

        # Text Box Frame
        text_frame = ctk.CTkFrame(self)
        text_frame.pack(pady=15, padx=20, fill=tk.BOTH, expand=True)

        # Text Box Label
        text_label = ctk.CTkLabel(
            text_frame,
            text="📝 Extracted Text Preview:",
            font=("Arial", 12, "bold")
        )
        text_label.pack(pady=(5, 10))

        # Text Box
        self.text_box = ctk.CTkTextbox(
            text_frame,
            font=("Arial", 13),
            corner_radius=8,
            wrap="word"
        )
        self.text_box.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.text_box.insert("0.0", "Your extracted PDF text will appear here...")

    def play_audio(self):
        """Play the generated audio file"""
        if self.audio_path and os.path.exists(self.audio_path):
            try:
                # Cross-platform audio playback
                if os.name == 'nt':  # Windows
                    os.startfile(self.audio_path)
                elif os.name == 'posix':  # macOS or Linux
                    if os.uname().sysname == 'Darwin':  # macOS
                        os.system(f'open "{self.audio_path}"')
                    else:  # Linux
                        os.system(f'xdg-open "{self.audio_path}"')
                self.update_status('▶ Playing audio...', "green")
            except Exception as e:
                self.update_status(f'Failed to play audio: {str(e)}', "red")
                print(f'Play error: {e}')
        else:
            self.update_status('Audio file not found. Please convert the PDF first.', "red")

    def start_converting(self):
        """Start the PDF to audio conversion process"""
        self.file_path = filedialog.askopenfilename(
            title="Select a PDF file", 
            filetypes=[("PDF files", "*.pdf")]
        )
        
        if not self.file_path:
            self.update_status('Selection canceled', 'orange')
            return
            
        self.file_name = os.path.basename(self.file_path)
        self.update_status(f"⏳ Processing: {self.file_name}...", "#1F6AA5")
        
        # Disable buttons during processing
        self.select_btn.configure(state="disabled")
        self.play_btn.configure(state="disabled")
        self.text_box.delete("0.0", "end")
        self.text_box.insert("0.0", "Processing PDF... Please wait.")
        
        # Start conversion in a separate thread
        threading.Thread(target=self.process_pdf, args=(self.file_path,), daemon=True).start()

    def process_pdf(self, file_path):
        """Process the PDF file and convert to audio"""
        try:
            self.update_status(f"📖 Reading: {self.file_name}...", "#1F6AA5")
            self.update_idletasks()
            
            # Extract text from PDF
            full_text = ''
            with pdfplumber.open(file_path) as pdf:
                total_pages = len(pdf.pages)
                for i, page in enumerate(pdf.pages, start=1):
                    text = page.extract_text()
                    if text:
                        full_text += text + "\n"
                    # Update progress
                    if i % 5 == 0 or i == total_pages:
                        self.update_status(f"📖 Reading page {i}/{total_pages}...", "#1F6AA5")
                        self.update_idletasks()
            
            if not full_text.strip():
                self.update_status("❌ No text could be extracted from the PDF", "red")
                self.after(0, self.reset_ui)
                return
            
            # Display extracted text
            self.after(0, lambda: self.text_box.delete("0.0", "end"))
            self.after(0, lambda: self.text_box.insert("0.0", full_text[:10000]))  # Show first 10000 chars
            
            self.update_status("🎵 Generating audio file...", "#1F6AA5")
            self.update_idletasks()
            
            # Generate audio
            output_filename = self.file_name.replace('.pdf', '.mp3') if self.file_name else 'output.mp3'
            self.audio_path = os.path.join(os.path.dirname(file_path), output_filename)
            
            # Run async conversion
            asyncio.run(self.text_to_speech(full_text, self.audio_path))
            
            self.update_status(f"✅ Audio saved to '{output_filename}' successfully!", "green")
            self.after(0, lambda: self.play_btn.configure(state="normal"))
            
        except pdfplumber.PDFSyntaxError:
            self.update_status("❌ Invalid or corrupted PDF file", "red")
        except Exception as e:
            self.update_status(f"❌ Error processing file: {str(e)[:50]}", "red")
            print(f"Error details: {e}")
        finally:
            self.after(0, self.reset_ui)

    def reset_ui(self):
        """Reset UI elements after processing"""
        self.select_btn.configure(state="normal")
        if not self.audio_path or not os.path.exists(self.audio_path):
            self.play_btn.configure(state="disabled")

    async def text_to_speech(self, text, output):
        """Convert text to speech using edge-tts"""
        try:
            # Split text into chunks for better processing
            chunk_size = 5000
            chunks = [text[i:i+chunk_size] for i in range(0, len(text), chunk_size)]
            
            print(f"Generating audio with {len(chunks)} chunks...")
            
            # Process first chunk (or all if small)
            tts = edge_tts.Communicate(text, "ar-EG-SalmaNeural" if any(ord(c) > 255 for c in text) else "en-US-JennyNeural")
            await tts.save(output)
            
        except Exception as e:
            print(f"Text-to-speech error: {e}")
            raise

    def update_status(self, text, color):
        """Update status label with colored text"""
        self.after(0, lambda: self.status_label.configure(text=text, text_color=color))


if __name__ == "__main__":
    app = PDF2Audio()
    app.mainloop()