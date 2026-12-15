function [colors, canonicalName] = pubfigPalette(name)
%PUBFIGPALETTE Return frozen RGB rows for a categorical palette.

requestedName = normalizeName(name, 'pubfigPalette');
catalog = pubfigLoadPaletteCatalog('pubfigPalette');
[entry, kind] = resolveName(catalog, requestedName);
if isempty(kind)
    error('pubfigPalette:UnknownPalette', 'Unknown palette name: %s', requestedName);
elseif ~strcmp(kind, 'categorical')
    error('pubfigPalette:WrongPaletteKind', ...
        'Palette "%s" is %s; pubfigPalette accepts categorical palettes only.', requestedName, kind);
end

canonicalName = char(string(entry.name));
hexValues = stringList(entry.colors);
if isempty(hexValues)
    error('pubfigPalette:InvalidCatalog', ...
        'Categorical palette "%s" has no colors.', canonicalName);
end

colors = zeros(numel(hexValues), 3);
for k = 1:numel(hexValues)
    hex = char(hexValues{k});
    if startsWith(hex, '#')
        hex = hex(2:end);
    end
    if numel(hex) ~= 6 || any(~ismember(upper(hex), '0123456789ABCDEF'))
        error('pubfigPalette:InvalidCatalog', ...
            'Categorical palette "%s" contains an invalid RGB hex color.', canonicalName);
    end
    colors(k, :) = [hex2dec(hex(1:2)), hex2dec(hex(3:4)), hex2dec(hex(5:6))] / 255;
end
end

function requestedName = normalizeName(name, errorPrefix)
if ~(ischar(name) && isrow(name)) && ~(isstring(name) && isscalar(name))
    error([errorPrefix ':InvalidName'], 'Palette name must be a character vector or string scalar.');
end
requestedName = lower(strrep(strtrim(char(string(name))), '_', '-'));
if isempty(requestedName)
    error([errorPrefix ':InvalidName'], 'Palette name cannot be empty.');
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
            error('pubfigPalette:InvalidCatalog', ...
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

function values = stringList(value)
if isstring(value)
    values = cellstr(value(:));
elseif ischar(value)
    values = cellstr(value);
elseif iscell(value)
    values = cell(size(value));
    for k = 1:numel(value)
        if ischar(value{k}) || (isstring(value{k}) && isscalar(value{k}))
            values{k} = char(string(value{k}));
        else
            error('pubfigPalette:InvalidCatalog', 'Categorical color entries must be strings.');
        end
    end
else
    error('pubfigPalette:InvalidCatalog', 'Categorical colors must be a string array.');
end
values = values(:);
end
