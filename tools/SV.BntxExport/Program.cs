using BnTxx;
using BnTxx.Formats;
using System.Drawing;
using System.Drawing.Imaging;
using System.Security.Cryptography;
using System.Text.Json;

if (args.Length != 2)
{
    Console.Error.WriteLine("Usage: SV.BntxExport <validated BNTX> <new output folder>");
    return 2;
}
var input = Path.GetFullPath(args[0]);
var output = Path.GetFullPath(args[1]);
if (Directory.Exists(output) || File.Exists(output))
    throw new IOException("Output must not exist");
Directory.CreateDirectory(output);
var results = new List<object>();
int failed = 0;
using var stream = new FileStream(input, FileMode.Open, FileAccess.Read);
string sourceHash = Convert.ToHexString(SHA256.HashData(stream));
stream.Position = 0;
var container = new BinaryTexture(stream);
if (container.Count == 0) throw new InvalidDataException("No textures");
for (int ordinal = 0; ordinal < container.Count; ordinal++)
{
    var t = container.Textures[ordinal];
    string file = ordinal.ToString("D5") + ".png";
    string dest = Path.Combine(output, file);
    try
    {
        if (t.Width < 1 || t.Height < 1 || t.Width > 32768 || t.Height > 32768 || t.ArrayCount != 1)
            throw new NotSupportedException("Only bounded, single-layer textures are supported");
        if (!PixelDecoder.TryDecode(t, out Bitmap bitmap) || bitmap == null)
            throw new NotSupportedException("Unsupported decoder format");
        using (bitmap)
        {
            if (bitmap.Width != t.Width || bitmap.Height != t.Height)
                throw new InvalidDataException("Dimension mismatch");
            bitmap.Save(dest, ImageFormat.Png);
        }
        using var png = File.OpenRead(dest);
        string hash = Convert.ToHexString(SHA256.HashData(png));
        results.Add(new { ordinal, name=t.Name, width=t.Width, height=t.Height, format=t.FormatType.ToString(), status="DECODED", file, sha256=hash });
    }
    catch (Exception e)
    {
        failed++;
        if (File.Exists(dest)) File.Delete(dest);
        results.Add(new { ordinal, name=t.Name, width=t.Width, height=t.Height, format=t.FormatType.ToString(), status="FAILED", error=e.Message });
    }
}
File.WriteAllText(Path.Combine(output,"textures.json"),JsonSerializer.Serialize(new {source_sha256=sourceHash,texture_count=container.Count,failed,results},new JsonSerializerOptions{WriteIndented=true}));
return failed == 0 ? 0 : 1;
