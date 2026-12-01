{
  description = "makemor";

  inputs = {
    nixpkgs.url = "github:nixos/nixpkgs?ref=nixos-unstable";
  };

  outputs = {nixpkgs, ...}: let
    forAllSystems = nixpkgs.lib.genAttrs [
      "aarch64-linux"
      "x86_64-linux"
      "x86_64-darwin"
      "aarch64-darwin"
    ];
  in {
    devShells = forAllSystems (
      system: let
        pkgs = nixpkgs.legacyPackages.${system};
        lib = pkgs.lib;
        python = pkgs.python314;
      in {
        default = pkgs.mkShell {
          packages = [python];
          buildInputs = lib.attrValues {
            inherit
              (pkgs)
              ty
              ruff
              uv
              ;
          };
          env = {
            # Make uv use the flake's Python, never system Python or uv-managed downloads
            UV_PYTHON = "${python}/bin/python3";
            UV_PYTHON_PREFERENCE = "only-system";
            UV_PYTHON_DOWNLOADS = "never";
          };
          shellHook = ''
            export LD_LIBRARY_PATH="${pkgs.lib.makeLibraryPath (with pkgs; [stdenv.cc.cc.lib zlib glib])}:$LD_LIBRARY_PATH"
            export SSL_CERT_FILE="${pkgs.cacert}/etc/ssl/certs/ca-bundle.crt"
            export SSL_CERT_DIR="${pkgs.cacert}/etc/ssl/certs"
          '';
        };
      }
    );
  };
}
