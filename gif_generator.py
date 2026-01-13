from PIL import Image, ImageSequence
import os

class GifGenerator:
    @staticmethod
    def extract_frames(gif_path, output_dir):
        """
        Extract frames from a GIF file.
        :param gif_path: Path to the source GIF file.
        :param output_dir: Directory to save the extracted frames.
        """
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            
        try:
            with Image.open(gif_path) as img:
                for i, frame in enumerate(ImageSequence.Iterator(img)):
                    frame_path = os.path.join(output_dir, f"frame_{i:03d}.png")
                    frame.save(frame_path)
            return True
        except Exception as e:
            print(f"Error extracting frames: {e}")
            raise e

    @staticmethod
    def create_gif(image_paths, output_path, duration=0.5, loop=0, resize=None):
        """
        Create a GIF from a list of images.
        
        :param image_paths: List of file paths to images.
        :param output_path: Path to save the generated GIF.
        :param duration: Duration of each frame in seconds.
        :param loop: Number of loops (0 for infinite).
        :param resize: Tuple (width, height) to resize images to, or None.
        """
        if not image_paths:
            raise ValueError("No images provided")

        frames = []
        for path in image_paths:
            try:
                img = Image.open(path)
                # Handle transparency (RGBA) by pasting on white background
                if img.mode == 'RGBA':
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    background.paste(img, mask=img.split()[3])
                    img = background
                elif img.mode != 'RGB':
                    img = img.convert('RGB')
                
                if resize:
                    img = img.resize(resize, Image.Resampling.LANCZOS)
                
                frames.append(img)
            except Exception as e:
                print(f"Error loading image {path}: {e}")

        if not frames:
            raise ValueError("No valid images found")

        # Save using PIL (it handles GIFs well)
        # Duration in PIL is in milliseconds
        duration_ms = int(duration * 1000)
        
        frames[0].save(
            output_path,
            save_all=True,
            append_images=frames[1:],
            optimize=False,
            duration=duration_ms,
            loop=loop
        )
        return True
