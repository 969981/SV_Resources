using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using PKHeX.Core;

// Reference namespace only. These IDs are not asserted to equal native icon IDs.
if (args.Length != 1)
    throw new ArgumentException("Expected new output directory");
var output = Path.GetFullPath(args[0]);
if (Directory.Exists(output) || File.Exists(output))
    throw new IOException("Output already exists");
Directory.CreateDirectory(output);
const string Revision = "96e33e7432d900e5345afdfd117eabfac43f5bbd";
var options = new JsonSerializerOptions { WriteIndented = true };
object[] EnumRows<T>() where T : struct, Enum =>
    Enum.GetNames<T>().Select(name => (object)new { name, id = Convert.ToInt32(Enum.Parse<T>(name)) }).ToArray();

var species = new List<object>();
foreach (var s in Enum.GetValues<Species>().Distinct())
{
    int national = (int)s;
    if (national is < 1 or > 1025)
        continue;
    var pk = new PK9 { Species = (ushort)national };
    if (pk.Species != national)
        throw new InvalidDataException($"PK9 species roundtrip: {national}");
    species.Add(new { name = s.ToString(), national_id = national, pk9_internal_id = pk.SpeciesInternal });
}
var pouches = new Dictionary<string, ushort[]> {
    ["medicine"] = ItemStorage9SV.Medicine.ToArray(),
    ["balls"] = ItemStorage9SV.Balls.ToArray(),
    ["battle"] = ItemStorage9SV.Battle.ToArray(),
    ["berry"] = ItemStorage9SV.Berry.ToArray(),
    ["other"] = ItemStorage9SV.Other.ToArray(),
    ["machine"] = ItemStorage9SV.Machine.ToArray(),
    ["treasure"] = ItemStorage9SV.Treasure.ToArray(),
    ["picnic"] = ItemStorage9SV.Picnic.ToArray(),
    ["event"] = ItemStorage9SV.Event.ToArray(),
    ["material"] = ItemStorage9SV.Material.ToArray(),
    ["unreleased"] = ItemStorage9SV.Unreleased.ToArray(),
};
if (species.Count != 1025 || pouches["balls"].Distinct().Count() != 28)
    throw new InvalidDataException("Reference coverage changed");
File.WriteAllText(Path.Combine(output, "pkhex-reference.json"), JsonSerializer.Serialize(new {
    revision = Revision,
    status = "PKHEX_REFERENCE_ONLY",
    species,
    gender = EnumRows<Gender>(),
    ball = EnumRows<Ball>(),
    ribbon_index = EnumRows<RibbonIndex>(),
    item_pouches = pouches,
    native_selector_mapping_confirmed = false,
}, options));
Console.WriteLine($"PKHeX reference species: {species.Count}, ball items: {pouches["balls"].Length}, ribbon enum names: {Enum.GetNames<RibbonIndex>().Length}");
