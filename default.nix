{ pkgs ? import <nixpkgs> {}
, lowercase ? false
, slashedZero ? true
, normalColon ? true
, mergeSymbols ? false
}:

let
  python = pkgs.python3.withPackages (ps: with ps; [
    fonttools
    skia-pathops
  ]);

in pkgs.stdenv.mkDerivation {

  pname = "myfonts";
  inherit (pkgs.courier-prime) version;

  src = pkgs.courier-prime;

  nativeBuildInputs = [ python ];

  dontUnpack = true;

  buildPhase = ''
    runHook preBuild

    mkdir -p build
    cd build

    ${if mergeSymbols then ''
      original="${pkgs.courier-prime}/share/fonts/truetype"
      symbols="${pkgs.corefonts}/share/fonts/truetype"

      for style in Regular Bold Italic BoldItalic; do
        case "$style" in
          Regular) symbol="Courier_New.ttf" ;;
          Bold) symbol="Courier_New_Bold.ttf" ;;
          Italic) symbol="Courier_New_Italic.ttf" ;;
          BoldItalic) symbol="Courier_New_Bold_Italic.ttf" ;;
        esac

        fonttools merge \
          "$original"/*-"$style.ttf" \
          "$symbols/$symbol"

        mv merged.ttf "MergedNew-$style.ttf"
      done
    '' else ''
      cp -r "$src/share/fonts/truetype/." .
      chmod -R u+w .
    ''}

    python ${./patch.py} \
      ${pkgs.lib.optionalString lowercase "--lowercase"} \
      ${pkgs.lib.optionalString slashedZero "--slashed-zero"} \
      ${pkgs.lib.optionalString normalColon "--normal-colon"} \
      .

    runHook postBuild
  '';

  installPhase = ''
    runHook preInstall

    mkdir -p "$out/share/fonts/truetype"
    cp -r . "$out/share/fonts/truetype/"

    runHook postInstall
  '';

  meta = pkgs.courier-prime.meta // {
    description = "Custom Courier Prime Fonts";
    license = if mergeSymbols then
      [
        pkgs.courier-prime.meta.license
        pkgs.corefonts.meta.license
      ]
    else
      pkgs.courier-prime.meta.license;
  };

}

