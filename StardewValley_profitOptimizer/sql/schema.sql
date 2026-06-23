alter table crops modify column name varchar(255);
alter table crops modify column processing_type varchar(255);
alter table crops modify column season varchar(255);

drop procedure if exists standardizeCrops;
delimiter //
create procedure standardizeCrops()
begin
    if not exists (select * from information_schema.columns where table_name = 'crops' and column_name = 'id' and table_schema = database()) then
        alter table crops add column id int auto_increment primary key first;
    end if;

    if exists (select * from information_schema.statistics where table_name = 'crops' and index_name = 'idx_crop_name' and table_schema = database()) then
        alter table crops drop index idx_crop_name;
    end if;
    if exists (select * from information_schema.statistics where table_name = 'crops' and index_name = 'idx_crop_season' and table_schema = database()) then
        alter table crops drop index idx_crop_season;
    end if;
end//
delimiter ;
call standardizeCrops();
drop procedure if exists standardizeCrops;

create index idx_crop_name on crops(name);
create index idx_crop_season on crops(season);

alter table seeds modify column seed_name varchar(255);

drop procedure if exists standardizeSeeds;
delimiter //
create procedure standardizeSeeds()
begin
    if not exists (select * from information_schema.columns where table_name = 'seeds' and column_name = 'id' and table_schema = database()) then
        alter table seeds add column id int auto_increment primary key first;
    end if;

    if exists (select * from information_schema.statistics where table_name = 'seeds' and index_name = 'idx_seed_name' and table_schema = database()) then
        alter table seeds drop index idx_seed_name;
    end if;
end//
delimiter ;
call standardizeSeeds();
drop procedure if exists standardizeSeeds;

create index idx_seed_name on seeds(seed_name);

alter table artisan_goods modify column good_name varchar(255);

drop procedure if exists standardizeArtisan;
delimiter //
create procedure standardizeArtisan()
begin
    if not exists (select * from information_schema.columns where table_name = 'artisan_goods' and column_name = 'id' and table_schema = database()) then
        alter table artisan_goods add column id int auto_increment primary key first;
    end if;
    if exists (select * from information_schema.statistics where table_name = 'artisan_goods' and index_name = 'idx_artisan_good_name' and table_schema = database()) then
        alter table artisan_goods drop index idx_artisan_good_name;
    end if;
end//
delimiter ;
call standardizeArtisan();
drop procedure if exists standardizeArtisan;

create index idx_artisan_good_name on artisan_goods(good_name);

drop table if exists crops_profit;
create table if not exists crops_profit as
select
    c.name as crop_name,
    c.season,
    c.growth_time,
    c.regrows,
    c.regrowth_days,
    c.processing_type,
    c.quality,
    c.profession,
    c.sell_price,
    coalesce(s.best_seed_price, 0) as seed_price,
    (c.sell_price - coalesce(s.best_seed_price, 0)) as raw_liquid_profit
from crops c
left join seeds s on lower(replace(c.seed, ' ', '_')) = s.seed_name or s.seed_name like concat('%', lower(replace(c.name, ' ', '_')), '%');

alter table crops_profit add column id int auto_increment primary key first;
alter table crops_profit modify column crop_name varchar(255);
alter table crops_profit modify column season varchar(255);
create index idx_analysis_name on crops_profit(crop_name);
create index idx_analysis_season on crops_profit(season);

drop table if exists goods_value;
create table goods_value as 
select
    g.good_name,
    g.processing_min,
    g.quality,
    g.profession,
    g.aged_days,
    g.multiplier,
    g.bonus,
    case
        when g.base_string like '%Vegetable%' then 'Vegetable'
        when g.base_string like '%Fruit%' then 'Fruit'
        when g.base_string like '%Juice%' then 'Juice'
        when g.base_string like '%Wine%' then 'Wine'
        when g.base_string like '%Fish%' then 'Fish'
        else 'Other'
    end as calc_target,
    g.sell_price
from artisan_goods g;

alter table goods_value add column id int auto_increment primary key first;
alter table goods_value modify column good_name varchar(255);
create index idx_goods_value on goods_value(good_name);

drop table if exists villager_gifts;
create table villager_gifts as
select name as item_name, 'Crop' as item_type, loved_by as villager_name, 'Love' as preference_tier from crops where loved_by is not null and loved_by != '' 
union all
select name as item_name, 'Crop' as item_type, liked_by as villager_name, 'Like' as preference_tier from crops where liked_by is not null and liked_by != ''
union all
select name as item_name, 'Crop' as item_type, disliked_by as villager_name, 'Dislike' as preference_tier from crops where disliked_by is not null and disliked_by != ''
union all
select name as item_name, 'Crop' as item_type, hated_by as villager_name, 'Hate' as preference_tier from crops where hated_by is not null and hated_by != ''
union all
select good_name as item_name, 'Artisan' as item_type, loved_by as villager_name, 'Love' as preference_tier from artisan_goods where loved_by is not null and loved_by != ''
union all
select good_name as item_name, 'Artisan' as item_type, liked_by as villager_name, 'Like' as preference_tier from artisan_goods where liked_by is not null and liked_by != ''
union all
select good_name as item_name, 'Artisan' as item_type, disliked_by as villager_name, 'Dislike' as preference_tier from artisan_goods where disliked_by is not null and disliked_by != ''
union all
select good_name as item_name, 'Artisan' as item_type, hated_by as villager_name, 'Hate' as preference_tier from artisan_goods where hated_by is not null and hated_by != '';

alter table villager_gifts modify column villager_name varchar(255);
create index idx_villager_name on villager_gifts(villager_name);
