from PIL import Image
import os

class GifGenerator:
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
