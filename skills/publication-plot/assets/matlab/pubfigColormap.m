function [rgb, kind] = pubfigColormap(name, n)
%PUBFIGCOLORMAP Return a resampled frozen continuous colormap table.

if nargin < 2 || isempty(n)
    n = 256;
end
if ~(isnumeric(n) && isscalar(n) && isreal(n) && isfinite(n) && n >= 1 && fix(n) == n)
    error('pubfigColormap:InvalidSize', 'n must be a positive integer scalar.');
end
requestedName = normalizeName(name);
reverse = endsWith(requestedName, '-r');
if reverse
    requestedName = extractBefore(requestedName, strlength(requestedName) - 1);
    requestedName = char(requestedName);
end

catalog = pubfigLoadPaletteCatalog('pubfigColormap');
[entry, kind] = resolveName(catalog, requestedName);
if isempty(kind)
    error('pubfigColormap:UnknownColormap', 'Unknown colormap name: %s', requestedName);
elseif ~strcmp(kind, 'continuous')
    error('pubfigColormap:WrongPaletteKind', ...
        'Palette "%s" is categorical; pubfigColormap accepts continuous maps only.', requestedName);
end

rgb = entry.rgb;
if ~isnumeric(rgb) || ~isreal(rgb) || size(rgb, 2) ~= 3 || size(rgb, 1) < 2 || ...
        any(~isfinite(rgb(:))) || any(rgb(:) < 0) || any(rgb(:) > 1)
    error('pubfigColormap:InvalidCatalog', ...
        'Continuous palette "%s" must have a finite N-by-3 RGB table in [0, 1].', entry.name);
end
if reverse
    rgb = flipud(rgb);
end
kind = char(string(entry.kind));
if ~any(strcmp(kind, {'sequential','diverging','cyclic'}))
    error('pubfigColormap:InvalidCatalog', ...
        'Continuous palette "%s" has unsupported kind "%s".', entry.name, kind);
end

tableSize = size(rgb, 1);
if n ~= tableSize
    sourcePosition = linspace(0, 1, tableSize);
    if n == 1
        samplePosition = 0;
    else
        samplePosition = linspace(0, 1, n);
    end
    rgb = interp1(sourcePosition, rgb, samplePosition, 'linear');
end
end

function requestedName = normalizeName(name)
if ~(ischar(name) && isrow(name)) && ~(isstring(name) && isscalar(name))
    error('pubfigColormap:InvalidName', 'Colormap name must be a character vector or string scalar.');
end
requestedName = lower(strrep(strtrim(char(string(name))), '_', '-'));
if isempty(requestedName)
    error('pubfigColormap:InvalidName', 'Colormap name cannot be empty.');
end
end

function [entry, kind] = resolveName(catalog, requestedName)
[entry, kind] = findDirect(catalog.categorical, requestedName, 'categorical');
if ~isempty(kind)
    return;
end
[entry, kind] = findDirect(catalog.continuous, requestedName, 'continuous');
if ~isempty(kind)
    return;
end

aliases = catalog.aliases;
for k = 1:numel(aliases)
    if strcmp(normalizeCatalogName(aliases(k).alias), requestedName)
        canonical = normalizeCatalogName(aliases(k).name);
        [entry, kind] = findDirect(catalog.categorical, canonical, 'categorical');
        if isempty(kind)
            [entry, kind] = findDirect(catalog.continuous, canonical, 'continuous');
        end
        if isempty(kind)
            error('pubfigColormap:InvalidCatalog', ...
                'Palette alias "%s" points to unknown palette "%s".', requestedName, canonical);
        end
        return;
    end
end
end

function [entry, kind] = findDirect(entries, requestedName, candidateKind)
entry = [];
kind = '';
for k = 1:numel(entries)
    if strcmp(normalizeCatalogName(entries(k).name), requestedName)
        entry = entries(k);
        kind = candidateKind;
        return;
    end
end
end

function value = normalizeCatalogName(value)
value = lower(strrep(strtrim(char(string(value))), '_', '-'));
end
