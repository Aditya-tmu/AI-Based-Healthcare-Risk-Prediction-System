/**
 * Compress an uploaded image in the browser to under 300 KB as WebP or JPEG
 * before sending it to /api/extract or Supabase Storage.
 * PDFs are passed through untouched (up to 2 MB).
 */
export async function compressReportFile(file, targetBytes = 300 * 1024) {
  if (!file) return null;
  if (file.type === "application/pdf") {
    return file;
  }
  if (!file.type.startsWith("image/")) {
    return file;
  }
  if (file.size <= targetBytes && (file.type === "image/webp" || file.type === "image/jpeg")) {
    return file;
  }

  const bitmap = await createImageBitmap(file);
  const maxSide = 1600;
  let { width, height } = bitmap;
  if (Math.max(width, height) > maxSide) {
    const scale = maxSide / Math.max(width, height);
    width = Math.round(width * scale);
    height = Math.round(height * scale);
  }

  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const ctx = canvas.getContext("2d");
  ctx.drawImage(bitmap, 0, 0, width, height);
  bitmap.close();

  const tryEncode = (mime, quality) =>
    new Promise((resolve) => canvas.toBlob((blob) => resolve(blob), mime, quality));

  let mime = "image/webp";
  let blob = await tryEncode(mime, 0.82);
  if (!blob || blob.type !== "image/webp") {
    mime = "image/jpeg";
    blob = await tryEncode(mime, 0.82);
  }

  let quality = 0.72;
  while (blob && blob.size > targetBytes && quality >= 0.35) {
    blob = await tryEncode(mime, quality);
    quality -= 0.12;
  }

  if (!blob) return file;
  const ext = mime === "image/webp" ? "webp" : "jpg";
  const baseName = file.name.replace(/\.[^.]+$/, "");
  return new File([blob], `${baseName}.${ext}`, { type: mime });
}
